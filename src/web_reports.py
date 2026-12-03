# web_reports.py - Catalogo de relatorios da Tela 6 (mapeia funcoes de src/operations.py)

import sys
from pathlib import Path

_SRC_DIR = str(Path(__file__).resolve().parent)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

import operations  # noqa: E402

CAT_AGREGACAO = "Agregações e Estatísticas"
CAT_JUNCOES = "Junções (JOINs)"
CAT_CONJUNTOS = "Conjuntos, Subconsultas e CTEs"
CAT_JANELA = "Janela, OLAP e PostgreSQL"


# Definir parametro do formulario de um relatorio
def _p(name, label, tipo, default=None, options=None):
    return {"name": name, "label": label, "type": tipo, "default": default, "options": options}


# Definir relatorio: id, categoria, titulo, badge SQL, funcao, parametros e colunas
def _r(id_, categoria, titulo, badge, funcao, colunas, params=None):
    return {"id": id_, "categoria": categoria, "titulo": titulo, "badge": badge,
            "funcao": funcao, "colunas": colunas, "params": params or []}


RELATORIOS = [
    # 1. Agregacoes e estatisticas
    _r("consultas-por-clinica", CAT_AGREGACAO, "Consultas por Clínica", "COUNT + LEFT JOIN + GROUP BY",
       "consultas_por_clinica", ["ID Clínica", "Clínica", "Total de Consultas"]),
    _r("peso-total-cliente", CAT_AGREGACAO, "Peso Total por Cliente", "SUM + GROUP BY",
       "peso_total_por_cliente", ["Cliente", "Peso Total (kg)"]),
    _r("peso-medio-especie", CAT_AGREGACAO, "Peso Médio por Espécie", "AVG + GROUP BY (Cão/Cao)",
       "peso_medio_por_especie", ["Espécie", "Peso Médio (kg)"]),
    _r("resumo-peso-especie", CAT_AGREGACAO, "Resumo Estatístico de Peso por Espécie",
       "MIN / MAX / AVG / BETWEEN / HAVING", "resumo_peso_por_especie",
       ["Espécie", "Animais", "Menor (kg)", "Maior (kg)", "Média (kg)"],
       [_p("peso_min", "Peso mínimo (kg)", "float", 5), _p("peso_max", "Peso máximo (kg)", "float", 30),
        _p("minimo_animais", "Mínimo de animais", "int", 1)]),
    _r("especies-populares", CAT_AGREGACAO, "Espécies Populares", "GROUP BY + HAVING",
       "especies_com_minimo_animais", ["Espécie", "Total", "Peso Médio (kg)"],
       [_p("minimo", "Exibir espécies com mais de N animais", "int", 2)]),
    _r("especies-atendidas", CAT_AGREGACAO, "Espécies Atendidas", "DISTINCT",
       "listar_especies_atendidas", ["Espécie"]),
    _r("todas-especies", CAT_AGREGACAO, "Todas as Espécies", "SELECT ALL",
       "listar_todas_especies_all", ["Espécie"]),
    _r("ordenacao-composta", CAT_AGREGACAO, "Animais em Ordenação Composta", "ORDER BY peso ASC, nome DESC",
       "listar_animais_ordenacao_composta", ["Nome", "Espécie", "Peso (kg)"]),
    _r("filtro-composto", CAT_AGREGACAO, "Filtro Lógico Composto", "OR / AND / NOT / < / <>",
       "filtrar_animais_composto", ["Nome", "Espécie", "Peso (kg)"],
       [_p("inicial1", "Inicial 1", "text", "L"), _p("inicial2", "Inicial 2", "text", "T"),
        _p("peso_minimo", "Peso mínimo (kg)", "float", 5), _p("especie_excluida", "Espécie excluída", "text", "Ave")]),
    # 2. Juncoes
    _r("animais-com-sem-consultas", CAT_JUNCOES, "Animais com ou sem Consultas", "LEFT OUTER JOIN",
       "listar_animais_com_ou_sem_consultas", ["Animal", "Espécie", "Data do Atendimento", "Motivo"]),
    _r("comparador-joins", CAT_JUNCOES, "Comparador Clínica × Consulta por Período",
       "INNER / LEFT / RIGHT / FULL OUTER JOIN", "comparar_joins_clinica_consulta",
       ["Clínica", "ID Consulta", "Data"],
       [_p("tipo_join", "Tipo de JOIN", "select", "LEFT", ["INNER", "LEFT", "RIGHT", "FULL"]),
        _p("data_inicio", "Data início", "date", "2025-05-01"), _p("data_fim", "Data fim", "date", "2025-05-31")]),
    _r("escala-cross", CAT_JUNCOES, "Escala Clínica × Veterinário", "CROSS JOIN",
       "combinar_clinicas_veterinarios_cross_join", ["Clínica", "Veterinário"]),
    # 3. Conjuntos, subconsultas e CTEs
    _r("consulta-e-vacina", CAT_CONJUNTOS, "Animais com Consulta E Vacina", "INTERSECT",
       "animais_consulta_e_vacina", ["ID", "Animal", "Espécie"]),
    _r("consulta-sem-vacina", CAT_CONJUNTOS, "Animais com Consulta SEM Vacina", "EXCEPT",
       "animais_consulta_sem_vacina", ["ID", "Animal", "Espécie"]),
    _r("sem-consulta", CAT_CONJUNTOS, "Animais sem Consulta", "NOT IN",
       "animais_sem_consulta_not_in", ["ID", "Animal", "Espécie"]),
    _r("acima-peso-especie", CAT_CONJUNTOS, "Animais acima do Peso da Espécie", "ALL / SOME",
       "animais_acima_peso_especie", ["Nome", "Espécie", "Peso (kg)"],
       [_p("especie", "Espécie de referência (Cão ou Cao)", "text", "Gato"),
        _p("modo", "Modo", "select", "ALL", ["ALL", "SOME"])]),
    _r("tutores-vacinados", CAT_CONJUNTOS, "Tutores com Animal Vacinado", "EXISTS",
       "clientes_com_animal_vacinado_exists", ["ID", "Tutor", "Telefone"]),
    _r("sem-vacina", CAT_CONJUNTOS, "Animais sem Vacina", "NOT EXISTS",
       "animais_sem_vacina_not_exists", ["ID", "Animal", "Espécie"]),
    _r("especies-unicas", CAT_CONJUNTOS, "Tutores com Espécies Únicas", "Equivalente a UNIQUE",
       "clientes_com_especies_unicas", ["ID", "Tutor"]),
    _r("peso-vs-media", CAT_CONJUNTOS, "Comparativo Peso vs Média Geral", "Subconsulta escalar + CAST / ::",
       "comparativo_peso_media_escalar", ["Nome", "Espécie", "Peso (kg)", "Média Geral (kg)", "Diferença (kg)"]),
    _r("resumo-tutor", CAT_CONJUNTOS, "Resumo por Tutor", "Subconsulta no FROM",
       "resumo_animais_por_tutor_from", ["Tutor", "Animais", "Peso Médio (kg)"],
       [_p("minimo_animais", "Mínimo de animais por tutor", "int", 1)]),
    _r("atendimentos-animal", CAT_CONJUNTOS, "Resumo de Atendimentos por Animal", "WITH (CTE) + COALESCE",
       "resumo_atendimentos_cte", ["ID", "Animal", "Espécie", "Consultas", "Vacinas"]),
    # 4. Janela, OLAP e PostgreSQL avancado
    _r("ranking-faixas", CAT_JANELA, "Ranking e Faixas de Porte", "RANK() OVER + NTILE(3)",
       "ranking_e_faixas_peso", ["Nome", "Espécie", "Peso (kg)", "Rank na Espécie", "Faixa (NTILE 3)"]),
    _r("linha-do-tempo", CAT_JANELA, "Linha do Tempo de Consultas", "ROW_NUMBER / DENSE_RANK / LAG / LEAD",
       "historico_consultas_janela_avancada",
       ["Animal", "Data", "Veterinário", "Ordem", "Dense Rank Peso", "Consulta Anterior", "Próxima Consulta"]),
    _r("olap-rollup", CAT_JANELA, "OLAP Consultas Clínica × Espécie", "GROUP BY ROLLUP + GROUPING() + COALESCE()",
       "olap_consultas_rollup", ["Clínica", "Espécie", "GRP Clínica", "GRP Espécie", "Total de Consultas"]),
    _r("olap-cube", CAT_JANELA, "OLAP Animais Espécie × Sexo", "GROUP BY CUBE + GROUPING()",
       "olap_animais_cube", ["Espécie", "Sexo", "GRP Espécie", "GRP Sexo", "Animais", "Peso Médio (kg)", "Peso Total (kg)"]),
    _r("idade-animais", CAT_JANELA, "Idade Exata dos Animais", "AGE / EXTRACT / DATE_PART",
       "relatorio_idade_animais", ["Nome", "Espécie", "Nascimento", "Idade (anos)", "Meses Extras"]),
    _r("volume-mensal", CAT_JANELA, "Volume Mensal de Consultas", "DATE_TRUNC / EXTRACT / NOW",
       "relatorio_consultas_por_mes", ["Mês", "Ano", "Clínica", "Consultas", "Gerado em"]),
    _r("extremos", CAT_JANELA, "Extremos de Peso e Próximos Marcos", "GREATEST / LEAST",
       "proximos_eventos_animais_extremos",
       ["Animal", "Peso (kg)", "Teto 25 kg", "Piso 5 kg", "Última Consulta", "Próxima Vacina", "Evento Mais Distante"]),
    _r("padrao-crmv", CAT_JANELA, "Padronização de CRMV e Texto", "LIKE '_' / UPPER / LOWER / SUBSTRING / REPLACE / LENGTH",
       "buscar_veterinarios_padrao_crmv", ["Veterinário", "Especialidade", "CRMV", "UF", "Telefone", "Tamanho do Nome"],
       [_p("padrao", "Padrão CRMV (coringa _)", "text", "CRMV-TO ____")]),
]

_POR_ID = {r["id"]: r for r in RELATORIOS}


# Catalogo publico (sem referencia a funcoes)
def catalogo():
    return [{"id": r["id"], "categoria": r["categoria"], "titulo": r["titulo"], "badge": r["badge"],
             "params": r["params"], "columns": r["colunas"]} for r in RELATORIOS]


# Converter valor recebido conforme o tipo do parametro
def _converter(p, bruto):
    texto = "" if bruto is None else str(bruto).strip()
    if texto == "":
        texto = "" if p["default"] is None else str(p["default"])
    rotulo = p["label"]
    try:
        if p["type"] == "int":
            return int(texto)
        if p["type"] == "float":
            return float(texto.replace(",", "."))
    except ValueError:
        raise ValueError(f"{rotulo} é inválido.")
    if p["type"] == "select" and texto not in p["options"]:
        raise ValueError(f"{rotulo} deve ser um de: {', '.join(p['options'])}.")
    if p["type"] == "date":
        from datetime import datetime
        try:
            datetime.strptime(texto, "%Y-%m-%d")
        except ValueError:
            raise ValueError(f"{rotulo} deve estar no formato AAAA-MM-DD.")
    return texto


# Executar relatorio pelo id e devolver colunas e linhas
def executar(conexao, id_relatorio, params):
    relatorio = _POR_ID.get(id_relatorio)
    if relatorio is None:
        raise LookupError(f"Relatório '{id_relatorio}' não encontrado.")
    params = params or {}
    argumentos = [_converter(p, params.get(p["name"])) for p in relatorio["params"]]
    linhas = getattr(operations, relatorio["funcao"])(conexao, *argumentos)
    return {"columns": relatorio["colunas"], "rows": [list(l) for l in linhas]}
