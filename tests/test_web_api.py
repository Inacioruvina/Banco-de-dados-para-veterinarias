import json
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request

from src import connection as connection_module
from src import web_server


class WebApiIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            conn = connection_module.get_connection()
            conn.close()
        except (ConnectionError, ValueError) as exc:
            raise unittest.SkipTest(f"PostgreSQL local indisponivel: {exc}")

        cls.server = web_server.criar_servidor(porta=0)
        cls.port = cls.server.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "server"):
            cls.server.shutdown()
            cls.server.server_close()
        try:
            with connection_module.managed_connection() as conn:
                cur = conn.cursor()
                try:
                    for tbl, pk in (
                        ("clinica", "id_clinica"),
                        ("cliente", "id_cliente"),
                        ("veterinario", "id_veterinario"),
                        ("animal", "id_animal"),
                        ("prontuario", "id_prontuario"),
                        ("cartao_vacina", "id_vacina"),
                        ("consulta", "id_consulta"),
                    ):
                        cur.execute(
                            f"SELECT setval(pg_get_serial_sequence('{tbl}', '{pk}'), "
                            f"COALESCE((SELECT MAX({pk}) FROM {tbl}), 1), "
                            f"(SELECT MAX({pk}) IS NOT NULL FROM {tbl}))"
                        )
                    conn.commit()
                finally:
                    cur.close()
        except Exception:
            pass

    def _req(self, metodo, caminho, body=None, headers=None):
        hdrs = dict(headers or {})
        dados = None
        if body is not None:
            dados = json.dumps(body).encode("utf-8")
            hdrs["Content-Type"] = "application/json"
        req = urllib.request.Request(f"{self.base}{caminho}", data=dados, headers=hdrs, method=metodo)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                raw = resp.read().decode("utf-8")
                ctype = resp.headers.get("Content-Type", "")
                return resp.status, json.loads(raw) if "application/json" in ctype else raw
        except urllib.error.HTTPError as err:
            with err:
                raw = err.read().decode("utf-8")
                ctype = err.headers.get("Content-Type", "")
            return err.code, json.loads(raw) if "application/json" in ctype else raw

    def test_arquivos_estaticos_das_7_telas_e_protecao_path(self):
        rotas = [
            "/",
            "/index.html",
            "/agendamentos.html",
            "/vacinacao.html",
            "/prontuarios.html",
            "/animais.html",
            "/veterinarios.html",
            "/relatorios.html",
            "/auditoria.html",
            "/css/styles.css",
            "/js/state.js",
            "/js/api.js",
            "/js/ui.js",
            "/js/shell.js",
            "/js/screens/agendamentos.js",
            "/js/screens/vacinacao.js",
            "/js/screens/prontuarios.js",
            "/js/screens/animais.js",
            "/js/screens/veterinarios.js",
            "/js/screens/relatorios.js",
            "/js/screens/auditoria.js",
        ]
        for r in rotas:
            status, body = self._req("GET", r)
            self.assertEqual(status, 200, f"Falha ao carregar estatico {r}")
            self.assertTrue(len(body) > 20)

        status_env, _ = self._req("GET", "/../.env")
        self.assertEqual(status_env, 404)

    def test_endpoints_leitura_e_todos_os_30_relatorios(self):
        endpoints = [
            "/api/health",
            "/api/clinicas",
            "/api/veterinarios?crmv_padrao=" + urllib.parse.quote("CRMV-TO ____"),
            "/api/clientes?q=Ana",
            "/api/animais?nome=lu",
            "/api/animais/1/ficha",
            "/api/contatos",
            "/api/agendamentos",
            "/api/vacinas/carteira",
            "/api/vacinas/buscar?nome=Anti-Rabica",
            "/api/vacinas/reforcos?qtd=2",
            "/api/prontuarios?filtro=todos",
            "/api/prontuarios?filtro=com_alergia",
            "/api/prontuarios?filtro=sem_alergia",
            "/api/prontuarios?filtro=natural_join",
            "/api/auditoria/constraints",
            "/api/auditoria/triggers",
        ]
        for ep in endpoints:
            status, payload = self._req("GET", ep)
            self.assertEqual(status, 200, f"Endpoint {ep} retornou {status}: {payload}")
            self.assertTrue(payload["ok"])

        status, cat = self._req("GET", "/api/relatorios")
        self.assertEqual(status, 200)
        self.assertEqual(len(cat["data"]), 30)

        for rel in cat["data"]:
            st, res = self._req("POST", f"/api/relatorios/{rel['id']}", {"params": {}})
            self.assertEqual(st, 200, f"Relatorio {rel['id']} falhou: {res}")
            self.assertGreater(len(res["data"]["rows"]), 0, f"Relatorio {rel['id']} vazio")

    def test_fluxo_completo_crud_set_null_restrict_e_limpeza(self):
        id_vet = None
        id_animal = None
        id_consulta = None
        try:
            # 1. Criar veterinario temporario
            st, r_vet = self._req(
                "POST",
                "/api/veterinarios",
                {
                    "nome": "Dr. Teste Web",
                    "crmv": "CRMV-TO 9999",
                    "telefone": "(63) 98999-9999",
                    "especialidade": "Cardiologia",
                    "id_clinica": 1,
                },
            )
            self.assertEqual(st, 200, r_vet)
            id_vet = r_vet["data"]["id_veterinario"]

            # 2. Criar animal temporario usando 'Cao' sem acento
            st, r_pet = self._req(
                "POST",
                "/api/animais",
                {
                    "nome": "BoltTempWeb",
                    "id_cliente": 1,
                    "especie": "Cao",
                    "raca": "SRD",
                    "sexo": "M",
                    "peso": 14.5,
                },
            )
            self.assertEqual(st, 200, r_pet)
            id_animal = r_pet["data"]["id_animal"]

            # 3. Agendar e concluir consulta via sp_concluir_consulta
            st, r_ag = self._req(
                "POST",
                "/api/agendamentos",
                {
                    "id_animal": id_animal,
                    "id_veterinario": id_vet,
                    "data_de_atendimento": "2027-01-20",
                    "horario": "11:30",
                    "motivo": "Teste integracao web",
                },
            )
            self.assertEqual(st, 200, r_ag)
            id_consulta = r_ag["data"]["id_consulta"]

            st, r_conc = self._req(
                "POST",
                f"/api/agendamentos/{id_consulta}/concluir",
                {"diagnostico": "Aprovado no exame", "observacoes": "Sem pendencias"},
            )
            self.assertEqual(st, 200, r_conc)

            # 4. Registrar vacina (trigger) e atualizar status (CASE WHEN)
            st, r_vac = self._req(
                "POST",
                "/api/vacinas",
                {
                    "id_animal": id_animal,
                    "id_veterinario": id_vet,
                    "nome_vacina": "Anti-Rabica",
                    "data_aplicacao": "2026-01-10",
                    "numero_da_dose": 1,
                    "proxima_dose": "2027-01-10",
                },
            )
            self.assertEqual(st, 200, r_vac)

            st, r_st = self._req("POST", "/api/vacinas/atualizar-status", {"id_animal": id_animal})
            self.assertEqual(st, 200, r_st)

            # 5. Remover veterinario -> consulta permanece intacta com ON DELETE SET NULL
            st, _ = self._req("DELETE", f"/api/veterinarios/{id_vet}")
            self.assertEqual(st, 200)
            id_vet = None

            st, ags = self._req("GET", "/api/agendamentos")
            consulta_web = next((a for a in ags["data"] if a["id_consulta"] == id_consulta), None)
            self.assertIsNotNone(consulta_web)
            self.assertEqual(consulta_web["veterinario"], "Veterinario nao atribuido/removido")

            # 6. Tentar remover animal com consulta -> 409 ON DELETE RESTRICT
            st, r_rest = self._req("DELETE", f"/api/animais/{id_animal}")
            self.assertEqual(st, 409)
            self.assertEqual(r_rest["error"]["kind"], "restricao")

            # 7. Remover consulta e depois remover animal (cascateia prontuario e vacina)
            st, _ = self._req("DELETE", f"/api/agendamentos/{id_consulta}")
            self.assertEqual(st, 200)
            id_consulta = None

            st, _ = self._req("DELETE", f"/api/animais/{id_animal}")
            self.assertEqual(st, 200)
            id_animal = None
        finally:
            if id_consulta is not None:
                self._req("DELETE", f"/api/agendamentos/{id_consulta}")
            if id_animal is not None:
                self._req("DELETE", f"/api/animais/{id_animal}")
            if id_vet is not None:
                self._req("DELETE", f"/api/veterinarios/{id_vet}")

    def test_validacao_perfil_role_header(self):
        st, res = self._req("GET", "/api/agendamentos", headers={"X-DB-Role": "role_atendente"})
        self.assertEqual(st, 200, res)

        st_bad, res_bad = self._req("GET", "/api/agendamentos", headers={"X-DB-Role": "hacker"})
        self.assertEqual(st_bad, 400)
        self.assertEqual(res_bad["error"]["kind"], "validacao")


if __name__ == "__main__":
    unittest.main()
