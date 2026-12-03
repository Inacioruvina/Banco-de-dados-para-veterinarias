# web_server.py - Servidor HTTP (biblioteca padrao) com API JSON e arquivos estaticos do site
# Execucao:  py -m src.web_server   OU   py src/web_server.py

import json
import mimetypes
import os
import re
import socket
import sys
from datetime import date, datetime, time
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

_SRC_DIR = str(Path(__file__).resolve().parent)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

import pyodbc  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

import services  # noqa: E402
import web_reports  # noqa: E402
from connection import PROJECT_ROOT, get_connection  # noqa: E402

WEB_DIR = PROJECT_ROOT / "web"
MAX_BODY = 1024 * 1024

# Perfis PostgreSQL aceitos no cabecalho X-DB-Role (lista fechada)
ROLES = {"admin": None, "role_atendente": "role_atendente", "role_veterinario": "role_veterinario"}

ROUTES = []


# ── Utilitarios HTTP ─────────────────────────────────────────────────────

# Registrar rota da API
def route(metodo, padrao):
    def decorador(funcao):
        ROUTES.append((metodo, re.compile("^" + padrao + "$"), funcao))
        return funcao
    return decorador


# Serializar tipos do banco (Decimal, data, hora) em JSON
def _json_default(valor):
    if isinstance(valor, Decimal):
        return float(valor)
    if isinstance(valor, (datetime, date)):
        return valor.isoformat()
    if isinstance(valor, time):
        return valor.strftime("%H:%M")
    return str(valor)


class ApiError(Exception):
    """Erro de API com tipo e status HTTP."""

    def __init__(self, status, kind, message, detail=None):
        super().__init__(message)
        self.status, self.kind, self.message, self.detail = status, kind, message, detail


# Limpar mensagem de erro do driver ODBC
def _limpar_mensagem(texto):
    texto = re.sub(r"^\[[0-9A-Z]{5}\]\s*", "", str(texto))
    texto = re.sub(r";?\s*\nError while executing the query.*$", "", texto, flags=re.S)
    texto = re.sub(r"\s*\(\d+\)\s*\(SQLExec\w*\)\s*$", "", texto)
    return re.sub(r"^(ERRO|ERROR):\s*", "", texto.strip())


# Traduzir erro do PostgreSQL / psqlODBC em ApiError
def classificar_erro_banco(exc, role="admin"):
    sqlstate = exc.args[0] if exc.args and isinstance(exc.args[0], str) else ""
    detalhe = _limpar_mensagem(exc.args[1] if len(exc.args) > 1 else exc)
    baixo = detalhe.lower()
    if sqlstate == "42501" or "permissão negada" in baixo or "permission denied" in baixo:
        quem = role if role != "admin" else "o perfil atual"
        return ApiError(403, "permissao", f"Permissão negada para {quem}: operação não autorizada pelo PostgreSQL (GRANT/REVOKE).", detalhe)
    if sqlstate == "23503" or "chave estrangeira" in baixo or "foreign key" in baixo:
        if any(p in baixo for p in ("referenciada", "referenced", "update or delete", "atualização ou exclusão")):
            return ApiError(409, "restricao", "Operação bloqueada pelo banco (ON DELETE RESTRICT): não é possível remover registro que possui consultas ou vínculos registrados.", detalhe)
        return ApiError(400, "referencia", "Referência inválida: o registro relacionado não existe.", detalhe)
    if sqlstate == "23505" or "unicidade" in baixo or "unique constraint" in baixo or "duplicar valor da chave" in baixo:
        return ApiError(409, "unico", "Violação de UNIQUE: CPF/CRMV duplicado ou choque de horário do veterinário.", detalhe)
    if (
        sqlstate in ("23514", "23502", "23000")
        or sqlstate.startswith("22")
        or "restrição de verificação" in baixo
        or "check constraint" in baixo
        or "não-nulo" in baixo
        or "not-null" in baixo
    ):
        return ApiError(400, "check", f"Violação de regra do banco (CHECK/NOT NULL/formato): {detalhe}", detalhe)
    if sqlstate in ("P0001", "HY000") and ("consulta com id" in baixo or "diagnostico" in baixo):
        return ApiError(400, "validacao", detalhe, detalhe)
    return ApiError(500, "banco", "Erro ao executar a operação no banco de dados.", detalhe)


# Contexto da requisicao entregue aos handlers
class Ctx:
    __slots__ = ("conn", "query", "body", "args", "role")

    def __init__(self, conn, query, body, args, role):
        self.conn, self.query, self.body, self.args, self.role = conn, query, body, args, role


# ── Rotas ────────────────────────────────────────────────────────────────

@route("GET", r"/api/health")
def health(ctx):
    return {"status": "ok"}


@route("GET", r"/api/clinicas")
def api_clinicas(ctx):
    return services.listar_clinicas(ctx.conn)


@route("POST", r"/api/clinicas")
def api_criar_clinica(ctx):
    return services.criar_clinica(ctx.conn, ctx.body), "Clínica cadastrada com sucesso!"


@route("GET", r"/api/veterinarios")
def api_veterinarios(ctx):
    return services.listar_veterinarios(ctx.conn, ctx.query.get("crmv_padrao"), ctx.query.get("id_clinica"))


@route("POST", r"/api/veterinarios")
def api_criar_veterinario(ctx):
    return services.criar_veterinario(ctx.conn, ctx.body), "Veterinário cadastrado com sucesso!"


@route("PUT", r"/api/veterinarios/(\d+)")
def api_atualizar_veterinario(ctx):
    return services.atualizar_veterinario(ctx.conn, int(ctx.args[0]), ctx.body), "Cadastro do veterinário atualizado!"


@route("DELETE", r"/api/veterinarios/(\d+)")
def api_remover_veterinario(ctx):
    return services.remover_veterinario(ctx.conn, int(ctx.args[0])), (
        "Veterinário removido. Histórico de consultas e vacinas preservado com "
        "'Veterinario nao atribuido/removido' (ON DELETE SET NULL)."
    )


@route("GET", r"/api/clientes")
def api_clientes(ctx):
    return services.listar_clientes(ctx.conn, ctx.query.get("q"), ctx.query.get("id_clinica"))


@route("POST", r"/api/clientes")
def api_criar_cliente(ctx):
    return services.criar_cliente(ctx.conn, ctx.body), "Tutor cadastrado com sucesso!"


@route("PUT", r"/api/clientes/(\d+)")
def api_atualizar_cliente(ctx):
    return services.atualizar_cliente(ctx.conn, int(ctx.args[0]), ctx.body), "Dados do tutor atualizados!"


@route("GET", r"/api/animais")
def api_animais(ctx):
    q = ctx.query
    return services.listar_animais(ctx.conn, q.get("nome"), q.get("prefixo"), q.get("peso_min"),
                                   q.get("faixa_min"), q.get("faixa_max"), q.get("id_animal"))


@route("GET", r"/api/animais/(\d+)/ficha")
def api_ficha_animal(ctx):
    return services.ficha_animal(ctx.conn, int(ctx.args[0]))


@route("POST", r"/api/animais")
def api_criar_animal(ctx):
    return services.criar_animal(ctx.conn, ctx.body), "Pet cadastrado com sucesso e prontuário inicial criado!"


@route("PUT", r"/api/animais/(\d+)")
def api_atualizar_animal(ctx):
    return services.atualizar_animal(ctx.conn, int(ctx.args[0]), ctx.body), "Dados do animal atualizados!"


@route("DELETE", r"/api/animais/(\d+)")
def api_remover_animal(ctx):
    return services.remover_animal(ctx.conn, int(ctx.args[0])), "Animal removido com sucesso!"


@route("GET", r"/api/contatos")
def api_contatos(ctx):
    return services.listar_contatos(ctx.conn)


@route("GET", r"/api/agendamentos")
def api_agendamentos(ctx):
    return services.listar_agendamentos(ctx.conn, ctx.query.get("id_clinica"), ctx.query.get("id_veterinario"))


@route("POST", r"/api/agendamentos")
def api_criar_agendamento(ctx):
    return services.criar_agendamento(ctx.conn, ctx.body), "Consulta agendada com sucesso!"


@route("POST", r"/api/agendamentos/(\d+)/concluir")
def api_concluir(ctx):
    id_consulta = int(ctx.args[0])
    return services.concluir_consulta(ctx.conn, id_consulta, ctx.body), (
        f"Consulta #{id_consulta} concluída e prontuário atualizado com sucesso!"
    )


@route("DELETE", r"/api/agendamentos/(\d+)")
def api_remover_agendamento(ctx):
    return services.remover_agendamento(ctx.conn, int(ctx.args[0])), "Agendamento removido com sucesso!"


@route("GET", r"/api/vacinas/carteira")
def api_carteira(ctx):
    return services.carteira_vacinal(ctx.conn)


@route("GET", r"/api/vacinas/buscar")
def api_buscar_vacina(ctx):
    return services.buscar_por_vacina(ctx.conn, ctx.query.get("nome"))


@route("GET", r"/api/vacinas/reforcos")
def api_reforcos(ctx):
    return services.reforcos(ctx.conn, ctx.query.get("id_animal"), ctx.query.get("qtd", 3))


@route("POST", r"/api/vacinas")
def api_registrar_vacina(ctx):
    return services.registrar_vacina(ctx.conn, ctx.body), "Vacina aplicada — prontuário atualizado automaticamente via Trigger!"


@route("POST", r"/api/vacinas/atualizar-status")
def api_status_vacinas(ctx):
    return services.atualizar_status_vacinas(ctx.conn, ctx.body.get("id_animal")), "Status das vacinas atualizado!"


@route("GET", r"/api/prontuarios")
def api_prontuarios(ctx):
    return services.listar_prontuarios(ctx.conn, ctx.query.get("filtro", "todos"))


@route("PUT", r"/api/prontuarios/(\d+)")
def api_atualizar_prontuario(ctx):
    return services.atualizar_prontuario(ctx.conn, int(ctx.args[0]), ctx.body), "Prontuário atualizado com sucesso!"


@route("GET", r"/api/relatorios")
def api_catalogo(ctx):
    return web_reports.catalogo()


@route("POST", r"/api/relatorios/([a-z0-9\-]+)")
def api_relatorio(ctx):
    return web_reports.executar(ctx.conn, ctx.args[0], ctx.body.get("params"))


@route("GET", r"/api/auditoria/constraints")
def api_constraints(ctx):
    return services.auditoria_constraints(ctx.conn)


@route("GET", r"/api/auditoria/triggers")
def api_triggers(ctx):
    return services.auditoria_triggers(ctx.conn)


# ── Servidor ─────────────────────────────────────────────────────────────

class Handler(BaseHTTPRequestHandler):
    server_version = "VetPalmas/1.0"
    protocol_version = "HTTP/1.1"

    # Enviar resposta JSON
    def _json(self, status, payload, so_cabecalho=False):
        corpo = json.dumps(payload, default=_json_default, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        if not so_cabecalho:
            self.wfile.write(corpo)

    # Enviar erro padronizado
    def _erro(self, erro):
        self._json(erro.status, {"ok": False, "error": {"kind": erro.kind, "message": erro.message, "detail": erro.detail}})

    # Ler corpo JSON
    def _corpo(self):
        tamanho = int(self.headers.get("Content-Length") or 0)
        if tamanho > MAX_BODY:
            raise ApiError(400, "validacao", "Corpo da requisição muito grande.")
        if tamanho == 0:
            return {}
        try:
            dados = json.loads(self.rfile.read(tamanho).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise ApiError(400, "validacao", "JSON inválido.")
        if not isinstance(dados, dict):
            raise ApiError(400, "validacao", "O corpo deve ser um objeto JSON.")
        return dados

    # Despachar rota da API com conexao por requisicao
    def _api(self, metodo, caminho, query):
        role = (self.headers.get("X-DB-Role") or "admin").strip()
        if role not in ROLES:
            raise ApiError(400, "validacao", "Perfil PostgreSQL inválido.")
        for metodo_rota, padrao, funcao in ROUTES:
            casou = padrao.match(caminho)
            if metodo_rota == metodo and casou:
                break
        else:
            raise ApiError(404, "nao_encontrado", "Rota não encontrada.")

        corpo = self._corpo() if metodo in ("POST", "PUT") else {}
        try:
            conexao = get_connection()
        except (ConnectionError, ValueError) as exc:
            raise ApiError(503, "conexao", str(exc))
        try:
            if ROLES[role]:
                conexao.cursor().execute(f"SET ROLE {ROLES[role]}")
            resultado = funcao(Ctx(conexao, query, corpo, casou.groups(), role))
            conexao.commit()
        except pyodbc.Error as exc:
            conexao.rollback()
            raise classificar_erro_banco(exc, role)
        except services.NotFoundError as exc:
            conexao.rollback()
            raise ApiError(404, "nao_encontrado", str(exc))
        except LookupError as exc:
            conexao.rollback()
            raise ApiError(404, "nao_encontrado", str(exc))
        except ValueError as exc:
            conexao.rollback()
            raise ApiError(400, "validacao", str(exc))
        finally:
            conexao.close()

        mensagem = None
        if isinstance(resultado, tuple):
            resultado, mensagem = resultado
        resposta = {"ok": True, "data": resultado}
        if mensagem:
            resposta["message"] = mensagem
        self._json(200, resposta)

    # Servir arquivo estatico de web/
    def _estatico(self, caminho, so_cabecalho=False):
        if caminho in ("", "/", "/index.html"):
            caminho = "/agendamentos.html"
        alvo = (WEB_DIR / unquote(caminho).lstrip("/")).resolve()
        if WEB_DIR.resolve() not in alvo.parents or not alvo.is_file():
            self._erro(ApiError(404, "nao_encontrado", "Arquivo não encontrado."))
            return
        tipo = mimetypes.guess_type(str(alvo))[0] or "application/octet-stream"
        if alvo.suffix in (".js", ".mjs"):
            tipo = "text/javascript"
        dados = alvo.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", f"{tipo}; charset=utf-8" if tipo.startswith("text/") else tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        if not so_cabecalho:
            self.wfile.write(dados)

    def _tratar(self, metodo):
        url = urlparse(self.path)
        try:
            if url.path.startswith("/api/"):
                query = {k: v[0] for k, v in parse_qs(url.query).items()}
                self._api("GET" if metodo == "HEAD" else metodo, url.path, query)
            elif metodo in ("GET", "HEAD"):
                self._estatico(url.path, so_cabecalho=(metodo == "HEAD"))
            else:
                self._erro(ApiError(405, "validacao", "Método não permitido."))
        except ApiError as erro:
            self._erro(erro)
        except Exception as exc:  # noqa: BLE001
            self._erro(ApiError(500, "banco", "Erro interno do servidor.", str(exc)))

    def do_HEAD(self):
        self._tratar("HEAD")

    def do_GET(self):
        self._tratar("GET")

    def do_POST(self):
        self._tratar("POST")

    def do_PUT(self):
        self._tratar("PUT")

    def do_DELETE(self):
        self._tratar("DELETE")

    def log_message(self, formato, *args):
        if os.getenv("WEB_LOG"):
            super().log_message(formato, *args)


class DualStackServer(ThreadingHTTPServer):
    """Escuta simultaneamente em IPv6 (::1) e IPv4 (127.0.0.1 / Wi-Fi)."""

    address_family = socket.AF_INET6

    def server_bind(self):
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        return super().server_bind()


# Descobrir IP local da placa de rede para exibir no terminal
def _ip_local():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


# Criar servidor (dual-stack por padrao quando host nao e fixado em IPv4)
def criar_servidor(host="127.0.0.1", porta=8000):
    if host in ("", "::", "0.0.0.0"):
        try:
            return DualStackServer(("::", porta), Handler)
        except OSError:
            return ThreadingHTTPServer(("0.0.0.0", porta), Handler)
    return ThreadingHTTPServer((host, porta), Handler)


def main():
    load_dotenv(PROJECT_ROOT / ".env")
    host = os.getenv("WEB_HOST", "::")
    porta = int(os.getenv("WEB_PORT", "8000"))
    servidor = criar_servidor(host=host, porta=porta)
    ip_rede = _ip_local()
    print(f"VetPalmas rodando!")
    print(f"  Local : http://localhost:{porta}")
    print(f"  Rede  : http://{ip_rede}:{porta}  (mesmo Wi-Fi)")
    print("  (Para outras redes, encaminhe a porta 8000 na aba Ports do VS Code)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")
    finally:
        servidor.server_close()


if __name__ == "__main__":
    main()
