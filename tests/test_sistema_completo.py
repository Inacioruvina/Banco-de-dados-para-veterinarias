import unittest
from pathlib import Path

import pyodbc

from src import connection as connection_module
from src import operations

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _extrair_todas_queries(caminho_sql: Path) -> list[str]:
    """Extrai todas as instruções SQL executáveis de sql/queries.sql."""
    conteudo = caminho_sql.read_text(encoding="utf-8")
    linhas = [
        linha for linha in conteudo.splitlines()
        if not linha.lstrip().startswith("--")
    ]
    texto = "\n".join(linhas)
    return [stmt.strip() for stmt in texto.split(";") if stmt.strip()]


class SistemaCompletoPostgresTests(unittest.TestCase):
    def setUp(self):
        try:
            self.ctx = connection_module.managed_connection()
            self.conn = self.ctx.__enter__()
        except (ConnectionError, ValueError) as exc:
            self.skipTest(f"PostgreSQL local indisponivel: {exc}")

    def tearDown(self):
        if hasattr(self, "conn") and self.conn is not None:
            self.conn.rollback()
            cur = self.conn.cursor()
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
                self.conn.commit()
            finally:
                cur.close()
            self.ctx.__exit__(None, None, None)

    def test_todas_queries_sql_executam_e_retornam_resultados(self):
        queries = _extrair_todas_queries(PROJECT_ROOT / "sql" / "queries.sql")
        self.assertGreaterEqual(len(queries), 44)
        cur = self.conn.cursor()
        try:
            for idx, sql in enumerate(queries, start=1):
                cur.execute(sql)
                rows = cur.fetchall()
                self.assertIsInstance(rows, list, f"Query #{idx} nao retornou lista")
                self.assertGreater(
                    len(rows),
                    0,
                    f"Query #{idx} retornou 0 linhas no banco populado:\n{sql}",
                )
        finally:
            cur.close()

    def test_todas_funcoes_operations_executam_no_postgres(self):
        self.assertGreater(len(operations.buscar_animais_por_peso(self.conn, 5)), 0)
        self.assertGreater(len(operations.list_by_vet(self.conn, 1)), 0)
        self.assertGreater(len(operations.listar_atendimentos_completos(self.conn)), 0)
        self.assertGreater(len(operations.listar_atendimentos_completos(self.conn, id_clinica=1)), 0)
        self.assertGreater(len(operations.listar_animais_com_ou_sem_consultas(self.conn)), 0)
        self.assertGreater(len(operations.listar_animais_prontuario_natural_join(self.conn)), 0)
        self.assertGreater(len(operations.consultas_por_clinica(self.conn)), 0)
        self.assertGreater(len(operations.find_vaccinated_animals(self.conn, "Anti-Rabica")), 0)
        self.assertGreater(len(operations.unified_contact_list(self.conn)), 0)
        self.assertGreater(len(operations.buscar_animais_faixa_peso(self.conn, 5, 30)), 0)
        self.assertGreater(len(operations.peso_total_por_cliente(self.conn)), 0)
        self.assertGreater(len(operations.listar_especies_atendidas(self.conn)), 0)
        self.assertGreater(len(operations.buscar_animais_por_nome(self.conn, "lu")), 0)
        self.assertGreater(len(operations.buscar_animais_por_prefixo_like(self.conn, "L")), 0)
        self.assertGreater(len(operations.peso_medio_por_especie(self.conn)), 0)
        self.assertGreater(len(operations.listar_animais_ordenacao_composta(self.conn)), 0)
        self.assertGreater(len(operations.especies_com_minimo_animais(self.conn, 2)), 0)
        self.assertGreater(len(operations.listar_todas_especies_all(self.conn)), 0)
        self.assertGreater(len(operations.filtrar_animais_composto(self.conn)), 0)
        self.assertGreater(len(operations.listar_prontuarios_por_alergia(self.conn, True)), 0)
        self.assertGreater(len(operations.listar_prontuarios_por_alergia(self.conn, False)), 0)
        for tipo in ("INNER", "LEFT", "RIGHT", "FULL"):
            self.assertGreater(
                len(operations.comparar_joins_clinica_consulta(self.conn, tipo)),
                0,
            )
        self.assertGreater(len(operations.combinar_clinicas_veterinarios_cross_join(self.conn)), 0)
        self.assertGreater(len(operations.resumo_peso_por_especie(self.conn, 5, 30, 2)), 0)
        self.assertGreater(len(operations.listar_agendamentos_view(self.conn)), 0)
        self.assertGreater(len(operations.listar_prontuarios_resumidos(self.conn)), 0)
        self.assertGreater(len(operations.listar_constraints_check(self.conn)), 0)
        self.assertGreater(len(operations.listar_triggers_banco(self.conn)), 0)
        self.assertGreater(len(operations.buscar_veterinarios_padrao_crmv(self.conn)), 0)
        self.assertGreater(len(operations.relatorio_idade_animais(self.conn)), 0)
        self.assertGreater(len(operations.relatorio_consultas_por_mes(self.conn)), 0)
        self.assertGreater(len(operations.carteira_vacinal_consolidada(self.conn)), 0)
        self.assertGreater(len(operations.historico_consultas_janela_avancada(self.conn)), 0)
        self.assertGreater(len(operations.proximos_eventos_animais_extremos(self.conn)), 0)

    def test_especie_cao_aceita_com_e_sem_acento_e_rejeita_invalida(self):
        cur = self.conn.cursor()
        try:
            cur.execute(
                "INSERT INTO animal (nome, especie, raca, sexo, peso, id_cliente) "
                "VALUES (?, ?, ?, ?, ?, ?) RETURNING id_animal",
                ("TesteComAcento", "Cão", "SRD", "M", 10.0, 1),
            )
            self.assertIsNotNone(cur.fetchone()[0])

            cur.execute(
                "INSERT INTO animal (nome, especie, raca, sexo, peso, id_cliente) "
                "VALUES (?, ?, ?, ?, ?, ?) RETURNING id_animal",
                ("TesteSemAcento", "Cao", "SRD", "F", 11.0, 1),
            )
            self.assertIsNotNone(cur.fetchone()[0])

            # Busca com 'Cão' e 'Cao' retorna exatamente os mesmos registros
            res_com = operations.animais_acima_peso_especie(self.conn, "Cão", "SOME")
            res_sem = operations.animais_acima_peso_especie(self.conn, "Cao", "SOME")
            self.assertEqual(res_com, res_sem)
            self.assertGreater(len(res_com), 0)

            with self.assertRaises(pyodbc.Error):
                cur.execute(
                    "INSERT INTO animal (nome, especie, peso, id_cliente) VALUES (?, ?, ?, ?)",
                    ("Piu", "Papagaio", 0.5, 1),
                )
        finally:
            cur.close()

    def test_deletar_veterinario_preserva_consultas_e_vacinas_com_set_null(self):
        cur = self.conn.cursor()
        try:
            cur.execute("SELECT COUNT(*) FROM consulta WHERE id_veterinario = 1")
            consultas_antes = cur.fetchone()[0]
            self.assertGreater(consultas_antes, 0)

            cur.execute("SELECT COUNT(*) FROM consulta")
            total_consultas_antes = cur.fetchone()[0]

            cur.execute("DELETE FROM veterinario WHERE id_veterinario = 1")

            cur.execute("SELECT COUNT(*) FROM consulta")
            total_consultas_depois = cur.fetchone()[0]
            self.assertEqual(total_consultas_antes, total_consultas_depois)

            cur.execute("SELECT COUNT(*) FROM consulta WHERE id_veterinario IS NULL")
            self.assertEqual(cur.fetchone()[0], consultas_antes)

            # View vw_agendamentos_resumo continua listando TODAS as consultas com COALESCE
            rows_view = operations.listar_agendamentos_view(self.conn)
            self.assertEqual(len(rows_view), total_consultas_antes)
            self.assertTrue(
                any("Veterinario nao atribuido/removido" in str(r[7]) for r in rows_view)
            )
        finally:
            cur.close()

    def test_restrict_impede_deletar_clinica_ou_animal_com_consulta(self):
        cur = self.conn.cursor()
        try:
            with self.assertRaises(pyodbc.Error):
                cur.execute("DELETE FROM clinica WHERE id_clinica = 1")
            self.conn.rollback()

            with self.assertRaises(pyodbc.Error):
                cur.execute("DELETE FROM animal WHERE id_animal = 1")
            self.conn.rollback()
        finally:
            cur.close()

    def test_roles_atendente_e_veterinario_permissoes(self):
        cur = self.conn.cursor()
        try:
            # role_atendente pode ler views mas NAO pode deletar prontuario (REVOKE DELETE)
            cur.execute("SET ROLE role_atendente")
            cur.execute("SELECT COUNT(*) FROM vw_agendamentos_resumo")
            self.assertGreater(cur.fetchone()[0], 0)
            with self.assertRaises(pyodbc.Error):
                cur.execute("DELETE FROM prontuario WHERE id_prontuario = 1")
            self.conn.rollback()

            # role_veterinario pode chamar sp_concluir_consulta
            cur.execute("SET ROLE role_veterinario")
            cur.execute("CALL sp_concluir_consulta(?, ?, ?)", (5, "Revisao OK pelo vet", None))
            cur.execute("SELECT status FROM consulta WHERE id_consulta = 5")
            self.assertEqual(cur.fetchone()[0], "Concluida")
            self.conn.rollback()
        finally:
            try:
                cur.execute("RESET ROLE")
            except pyodbc.Error:
                pass
            cur.close()

    def test_procedure_concluir_consulta_e_trigger_vacina(self):
        cur = self.conn.cursor()
        try:
            # Conclui consulta agendada #5 (Luna)
            cur.execute(
                "CALL sp_concluir_consulta(?, ?, ?)",
                (5, "Check-up aprovado", "Retorno anual"),
            )
            cur.execute(
                "SELECT status, diagnostico FROM consulta WHERE id_consulta = 5"
            )
            status, diag = cur.fetchone()
            self.assertEqual(status, "Concluida")
            self.assertEqual(diag, "Check-up aprovado")

            cur.execute("SELECT historico_saude FROM prontuario WHERE id_animal = 1")
            hist = cur.fetchone()[0]
            self.assertIn("Consulta #5: Check-up aprovado", hist)

            # Insere vacina e verifica disparo do trigger trg_atualiza_prontuario_vacina
            cur.execute(
                "INSERT INTO cartao_vacina (nome_vacina, data_aplicacao, numero_da_dose, id_animal, id_veterinario) "
                "VALUES (?, CURRENT_DATE, ?, ?, ?)",
                ("Gripe Canina", 1, 1, 1),
            )
            cur.execute("SELECT historico_saude FROM prontuario WHERE id_animal = 1")
            hist_pos_vacina = cur.fetchone()[0]
            self.assertIn("Vacina: Gripe Canina", hist_pos_vacina)
        finally:
            cur.close()


if __name__ == "__main__":
    unittest.main()
