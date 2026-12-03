import re
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from src import connection as connection_module
from src import operations


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _extrair_queries_integrante_3(caminho_sql: Path) -> list[str]:
    """Extrai as consultas SQL das seções 24 a 38 de sql/queries.sql."""
    conteudo = caminho_sql.read_text(encoding="utf-8")
    marcador_inicio = "-- PARTE INTEGRANTE 3:"
    marcador_fim = "-- FIM PARTE INTEGRANTE 3"
    self_idx = conteudo.find(marcador_inicio)
    if self_idx == -1:
        raise AssertionError("Bloco do Integrante 3 não encontrado em sql/queries.sql")
    fim_idx = conteudo.find(marcador_fim, self_idx)
    bloco = conteudo[self_idx:fim_idx] if fim_idx != -1 else conteudo[self_idx:]
    linhas_sem_comentario = [
        linha for linha in bloco.splitlines() if not linha.lstrip().startswith("--")
    ]
    texto_limpo = "\n".join(linhas_sem_comentario)
    return [stmt.strip() for stmt in texto_limpo.split(";") if stmt.strip()]


class OperationsUnitTests(unittest.TestCase):
    def _mock_conn(self, fetchall_result=None, fetchone_result=None):
        conn = MagicMock()
        cursor = MagicMock()
        cursor.fetchall.return_value = fetchall_result if fetchall_result is not None else []
        cursor.fetchone.return_value = fetchone_result
        conn.cursor.return_value = cursor
        return conn, cursor

    def test_animais_acima_peso_especie_usa_parametro_interrogacao(self):
        conn, cursor = self._mock_conn([("Thor", "Cao", 32.0)])
        res = operations.animais_acima_peso_especie(conn, "Gato", modo="all")
        self.assertEqual(res, [("Thor", "Cao", 32.0)])
        sql, params = cursor.execute.call_args.args
        self.assertIn("> ALL", sql)
        self.assertIn("?", sql)
        self.assertEqual(params, ("Gato",))
        cursor.close.assert_called_once()

    def test_animais_acima_peso_especie_rejeita_modo_invalido(self):
        conn, cursor = self._mock_conn()
        with self.assertRaises(ValueError):
            operations.animais_acima_peso_especie(conn, "Gato", modo="DROP TABLE")
        cursor.execute.assert_not_called()

    def test_resumo_animais_por_tutor_from_usa_parametro_interrogacao(self):
        conn, cursor = self._mock_conn([("Ana Exemplo", 2, 8.4)])
        res = operations.resumo_animais_por_tutor_from(conn, minimo_animais=2)
        self.assertEqual(len(res), 1)
        sql, params = cursor.execute.call_args.args
        self.assertIn("WHERE resumo.qtd_animais >= ?", sql)
        self.assertEqual(params, (2,))
        cursor.close.assert_called_once()

    def test_calendario_reforcos_recursivo_usa_parametros_e_valida_qtd(self):
        conn, cursor = self._mock_conn([])
        operations.calendario_reforcos_recursivo(conn, id_animal=1, qtd_reforcos=3)
        sql, params = cursor.execute.call_args.args
        self.assertIn("WITH RECURSIVE", sql)
        self.assertIn("cv.id_animal = ?", sql)
        self.assertIn("r.numero_reforco < ?", sql)
        self.assertEqual(params, (1, 3))
        cursor.close.assert_called_once()

        with self.assertRaises(ValueError):
            operations.calendario_reforcos_recursivo(conn, qtd_reforcos=0)

    def test_buscar_resumo_animal_por_id_usa_fetchone_e_parametro(self):
        conn, cursor = self._mock_conn(fetchone_result=(1, "Luna", "Cao", "Vira-lata", 12.5, 1, 1))
        res = operations.buscar_resumo_animal_por_id(conn, 1)
        self.assertEqual(res[1], "Luna")
        sql, params = cursor.execute.call_args.args
        self.assertIn("WHERE a.id_animal = ?", sql)
        self.assertEqual(params, (1,))
        cursor.fetchone.assert_called_once()
        cursor.fetchall.assert_not_called()
        cursor.close.assert_called_once()

    def test_buscar_resumo_animal_por_id_retorna_none_quando_ausente(self):
        conn, cursor = self._mock_conn(fetchone_result=None)
        res = operations.buscar_resumo_animal_por_id(conn, 99999)
        self.assertIsNone(res)
        cursor.fetchone.assert_called_once()


class Integrante3PostgresIntegrationTests(unittest.TestCase):
    def test_todas_funcoes_operations_e_queries_sql_executam_no_postgres(self):
        try:
            ctx = connection_module.managed_connection()
            conn = ctx.__enter__()
        except (ConnectionError, ValueError) as exc:
            self.skipTest(f"PostgreSQL local indisponivel para teste de integracao: {exc}")

        try:
            # 1. Executa todas as 15 funções novas do Integrante 3
            self.assertIsInstance(operations.animais_consulta_e_vacina(conn), list)
            self.assertIsInstance(operations.animais_consulta_sem_vacina(conn), list)
            self.assertIsInstance(operations.animais_sem_consulta_not_in(conn), list)
            self.assertIsInstance(operations.animais_acima_peso_especie(conn, "Gato", "ALL"), list)
            self.assertIsInstance(operations.animais_acima_peso_especie(conn, "Cao", "SOME"), list)
            self.assertIsInstance(operations.clientes_com_animal_vacinado_exists(conn), list)
            self.assertIsInstance(operations.animais_sem_vacina_not_exists(conn), list)
            self.assertIsInstance(operations.clientes_com_especies_unicas(conn), list)
            self.assertIsInstance(operations.comparativo_peso_media_escalar(conn), list)
            self.assertIsInstance(operations.resumo_animais_por_tutor_from(conn, 1), list)
            self.assertIsInstance(operations.resumo_atendimentos_cte(conn), list)
            self.assertIsInstance(operations.calendario_reforcos_recursivo(conn, None, 3), list)
            self.assertIsInstance(operations.ranking_e_faixas_peso(conn), list)
            self.assertIsInstance(operations.olap_consultas_rollup(conn), list)
            self.assertIsInstance(operations.olap_animais_cube(conn), list)

            resumo_1 = operations.buscar_resumo_animal_por_id(conn, 1)
            self.assertIsNotNone(resumo_1)
            self.assertIsNone(operations.buscar_resumo_animal_por_id(conn, -1))

            # 2. Executa todas as 15 consultas SQL (seções 24 a 38) de sql/queries.sql
            queries = _extrair_queries_integrante_3(PROJECT_ROOT / "sql" / "queries.sql")
            self.assertEqual(len(queries), 15)
            cur = conn.cursor()
            try:
                for idx, sql in enumerate(queries, start=24):
                    cur.execute(sql)
                    rows = cur.fetchall()
                    self.assertIsInstance(rows, list, f"Query {idx} nao retornou lista")
                    self.assertTrue(
                        len(rows) > 0,
                        f"Query {idx} retornou 0 linhas no banco populado:\n{sql}",
                    )
            finally:
                cur.close()
        finally:
            ctx.__exit__(None, None, None)


if __name__ == "__main__":
    unittest.main()
