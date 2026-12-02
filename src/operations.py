# ----------------------------------------------------------------------------------------
# operations.py  |  Funções de consulta (DQL) via pyodbc
# Todas usam marcador '?' para parametrização (padrão pyodbc / prevenção SQL Injection).
# ----------------------------------------------------------------------------------------


# ── 1. Busca por peso mínimo ───────────────────────────────────────────
def buscar_animais_por_peso(conexao, peso_minimo):
    """Retorna animais com peso maior que 'peso_minimo'."""
    cursor = conexao.cursor()

    sql = """
        SELECT nome, especie, raca, peso
        FROM animal
        WHERE peso > ?
        ORDER BY peso DESC;
    """

    cursor.execute(sql, (peso_minimo,))
    resultados = cursor.fetchall()
    cursor.close()

    return resultados


# Alias retrocompatível
search_by_weight = buscar_animais_por_peso


# ── 2. Consultas por veterinário ───────────────────────────────────────
def list_by_vet(conexao, id_vet):
    """Lista consultas realizadas por um veterinário (INNER JOIN)."""
    cursor = conexao.cursor()

    sql = """
        SELECT c.data_de_atendimento, c.motivo, c.diagnostico, a.nome AS nome_animal
        FROM consulta AS c
        JOIN animal AS a ON c.id_animal = a.id_animal
        WHERE c.id_veterinario = ?
        ORDER BY c.data_de_atendimento DESC;
    """

    cursor.execute(sql, (id_vet,))
    resultados = cursor.fetchall()
    cursor.close()

    return resultados


# ── 3. Total de consultas por clínica (COUNT + GROUP BY) ───────────────
def consultas_por_clinica(conexao):
    """Conta consultas agrupadas por clínica (LEFT JOIN + COUNT + GROUP BY)."""
    cursor = conexao.cursor()

    sql = """
        SELECT cl.id_clinica, cl.nome, COUNT(c.id_consulta) AS total_consultas
        FROM clinica AS cl
        LEFT JOIN consulta AS c ON cl.id_clinica = c.id_clinica
        GROUP BY cl.id_clinica, cl.nome
        ORDER BY total_consultas DESC;
    """

    cursor.execute(sql)
    resultados = cursor.fetchall()
    cursor.close()

    return resultados


# ── 4. Animais vacinados com determinada vacina (SUB QUERY) ────────────
def find_vaccinated_animals(conexao, nome_vacina):
    """Busca animais vacinados com uma vacina específica (IN + subconsulta)."""
    cursor = conexao.cursor()

    sql = """
        SELECT nome, especie
        FROM animal
        WHERE id_animal IN (
            SELECT id_animal
            FROM cartao_vacina
            WHERE nome_vacina = ?
        )
    """

    cursor.execute(sql, (nome_vacina,))
    resultados = cursor.fetchall()
    cursor.close()

    return resultados


# Alias retrocompatível (reports.py antigo usava 'find_vaccined_animals')
find_vaccined_animals = find_vaccinated_animals


# ── 5. Lista unificada de contatos (UNION) ─────────────────────────────
def unified_contact_list(conexao):
    """Une nomes e telefones de clientes e veterinários (UNION)."""
    cursor = conexao.cursor()

    sql = """
        SELECT nome, telefone
        FROM cliente
        UNION
        SELECT nome, telefone
        FROM veterinario
        ORDER BY nome ASC;
    """

    cursor.execute(sql)
    resultados = cursor.fetchall()
    cursor.close()

    return resultados


# ── 6. Animais por faixa de peso (BETWEEN) ─────────────────────────────
def buscar_animais_faixa_peso(conexao, peso_min, peso_max):
    """Retorna animais dentro de uma faixa de peso (BETWEEN)."""
    cursor = conexao.cursor()

    sql = """
        SELECT nome, especie, peso
        FROM animal
        WHERE peso BETWEEN ? AND ?
        ORDER BY peso ASC;
    """

    cursor.execute(sql, (peso_min, peso_max))
    resultados = cursor.fetchall()
    cursor.close()

    return resultados


# ── 7. Peso total por cliente (SUM + GROUP BY) ─────────────────────────
def peso_total_por_cliente(conexao):
    """Soma do peso total dos animais de cada cliente (SUM + GROUP BY)."""
    cursor = conexao.cursor()

    sql = """
        SELECT c.nome AS nome_cliente, SUM(a.peso) AS peso_total_animais
        FROM cliente AS c
        JOIN animal AS a ON c.id_cliente = a.id_cliente
        GROUP BY c.id_cliente, c.nome
        ORDER BY peso_total_animais DESC;
    """

    cursor.execute(sql)
    resultados = cursor.fetchall()
    cursor.close()

    return resultados


# ── 8. Espécies distintas atendidas (DISTINCT) ─────────────────────────
def listar_especies_atendidas(conexao):
    """Lista espécies distintas que já tiveram consulta (DISTINCT)."""
    cursor = conexao.cursor()

    sql = """
        SELECT DISTINCT a.especie
        FROM animal AS a
        JOIN consulta AS c ON c.id_animal = a.id_animal
        ORDER BY a.especie ASC;
    """

    cursor.execute(sql)
    resultados = cursor.fetchall()
    cursor.close()

    return resultados

# ----------------------------------------------------------------------------------------

def buscar_animais_por_nome(conexao, trecho_nome):
    """Busca animais por uma parte do nome."""
    sql = """
        SELECT nome, especie, peso
        FROM animal
        WHERE nome ILIKE ?
        ORDER BY nome ASC, id_animal ASC;
    """

    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (f"%{trecho_nome}%",))
        return cursor.fetchall()
    finally:
        cursor.close()

def resumo_peso_por_especie(conexao, peso_min, peso_max, minimo_animais):
    """Calcula as estatísticas de peso por espécie dentro da faixa informada."""
    sql = """
        SELECT especie,
               COUNT(*) AS total_animais,
               MIN(peso) AS menor_peso,
               MAX(peso) AS maior_peso,
               AVG(peso) AS peso_medio
        FROM animal
        WHERE peso BETWEEN ? AND ?
        GROUP BY especie
        HAVING COUNT(*) >= ?
        ORDER BY total_animais DESC, especie ASC;
    """

    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (peso_min, peso_max, minimo_animais))
        return cursor.fetchall()
    finally:
        cursor.close()


# ── Consultas Avançadas (Integrante 3: Conjuntos, Subconsultas, Janela/OLAP) ──


def animais_consulta_e_vacina(conexao):
    """Retorna animais que possuem consulta E também vacina registrada (INTERSECT)."""
    sql = """
        SELECT a.id_animal, a.nome, a.especie
        FROM consulta AS c
        JOIN animal AS a ON a.id_animal = c.id_animal
        INTERSECT
        SELECT a.id_animal, a.nome, a.especie
        FROM cartao_vacina AS cv
        JOIN animal AS a ON a.id_animal = cv.id_animal
        ORDER BY nome ASC, id_animal ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


def animais_consulta_sem_vacina(conexao):
    """Retorna animais que tiveram consulta, mas não possuem vacina (EXCEPT)."""
    sql = """
        SELECT a.id_animal, a.nome, a.especie
        FROM consulta AS c
        JOIN animal AS a ON a.id_animal = c.id_animal
        EXCEPT
        SELECT a.id_animal, a.nome, a.especie
        FROM cartao_vacina AS cv
        JOIN animal AS a ON a.id_animal = cv.id_animal
        ORDER BY nome ASC, id_animal ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


def animais_sem_consulta_not_in(conexao):
    """Lista animais que nunca realizaram consulta (NOT IN com guarda IS NOT NULL)."""
    sql = """
        SELECT id_animal, nome, especie
        FROM animal
        WHERE id_animal NOT IN (
            SELECT id_animal
            FROM consulta
            WHERE id_animal IS NOT NULL
        )
        ORDER BY nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


def animais_acima_peso_especie(conexao, especie, modo="ALL"):
    """Lista animais com peso maior que ALL ou SOME/ANY da espécie informada."""
    modo_normalizado = str(modo).strip().upper()
    operadores_validos = {"ALL": "ALL", "SOME": "SOME", "ANY": "ANY"}
    if modo_normalizado not in operadores_validos:
        raise ValueError("Modo inválido. Use 'ALL', 'SOME' ou 'ANY'.")
    quantificador = operadores_validos[modo_normalizado]

    sql = f"""
        SELECT nome, especie, peso
        FROM animal
        WHERE peso > {quantificador} (
            SELECT peso
            FROM animal
            WHERE especie = ?
              AND peso IS NOT NULL
        )
        ORDER BY peso DESC, nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (especie,))
        return cursor.fetchall()
    finally:
        cursor.close()


def clientes_com_animal_vacinado_exists(conexao):
    """Lista clientes que possuem ao menos um animal vacinado (EXISTS)."""
    sql = """
        SELECT c.id_cliente, c.nome, c.telefone
        FROM cliente AS c
        WHERE EXISTS (
            SELECT 1
            FROM animal AS a
            JOIN cartao_vacina AS cv ON cv.id_animal = a.id_animal
            WHERE a.id_cliente = c.id_cliente
        )
        ORDER BY c.nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


def animais_sem_vacina_not_exists(conexao):
    """Lista animais sem nenhuma vacina registrada (NOT EXISTS)."""
    sql = """
        SELECT a.id_animal, a.nome, a.especie
        FROM animal AS a
        WHERE NOT EXISTS (
            SELECT 1
            FROM cartao_vacina AS cv
            WHERE cv.id_animal = a.id_animal
        )
        ORDER BY a.nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


def clientes_com_especies_unicas(conexao):
    """Equivalente PostgreSQL ao predicado UNIQUE: tutores sem espécie repetida."""
    sql = """
        SELECT c.id_cliente, c.nome
        FROM cliente AS c
        WHERE NOT EXISTS (
            SELECT 1
            FROM animal AS a
            WHERE a.id_cliente = c.id_cliente
            GROUP BY a.especie
            HAVING COUNT(*) > 1
        )
        ORDER BY c.nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


def comparativo_peso_media_escalar(conexao):
    """Compara peso de cada animal com a média geral (subconsulta escalar + CAST/::)."""
    sql = """
        SELECT
            nome,
            especie,
            peso,
            CAST((SELECT AVG(peso) FROM animal) AS NUMERIC(10, 2)) AS media_geral,
            (peso - (SELECT AVG(peso) FROM animal))::NUMERIC(10, 2) AS diferenca_media
        FROM animal
        ORDER BY peso DESC, nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


def resumo_animais_por_tutor_from(conexao, minimo_animais=1):
    """Agrupa estatísticas de animais por tutor usando subconsulta no FROM."""
    sql = """
        SELECT
            c.nome AS tutor,
            resumo.qtd_animais,
            COALESCE(CAST(resumo.peso_medio AS NUMERIC(10, 2)), 0.00) AS peso_medio
        FROM cliente AS c
        JOIN (
            SELECT
                id_cliente,
                COUNT(*) AS qtd_animais,
                AVG(peso) AS peso_medio
            FROM animal
            GROUP BY id_cliente
        ) AS resumo ON resumo.id_cliente = c.id_cliente
        WHERE resumo.qtd_animais >= ?
        ORDER BY resumo.qtd_animais DESC, c.nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (minimo_animais,))
        return cursor.fetchall()
    finally:
        cursor.close()


def resumo_atendimentos_cte(conexao):
    """Consolida consultas e vacinas por animal usando WITH (CTEs) e COALESCE."""
    sql = """
        WITH consultas_por_animal AS (
            SELECT id_animal, COUNT(*) AS total_consultas
            FROM consulta
            GROUP BY id_animal
        ),
        vacinas_por_animal AS (
            SELECT id_animal, COUNT(*) AS total_vacinas
            FROM cartao_vacina
            GROUP BY id_animal
        )
        SELECT
            a.id_animal,
            a.nome AS animal,
            a.especie,
            COALESCE(cpa.total_consultas, 0) AS total_consultas,
            COALESCE(vpa.total_vacinas, 0) AS total_vacinas
        FROM animal AS a
        LEFT JOIN consultas_por_animal AS cpa ON cpa.id_animal = a.id_animal
        LEFT JOIN vacinas_por_animal AS vpa ON vpa.id_animal = a.id_animal
        ORDER BY total_consultas DESC, total_vacinas DESC, a.nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


def calendario_reforcos_recursivo(conexao, id_animal=None, qtd_reforcos=3):
    """Projeta reforços anuais de vacinas via WITH RECURSIVE."""
    if isinstance(qtd_reforcos, bool) or not isinstance(qtd_reforcos, int) or qtd_reforcos < 1:
        raise ValueError("qtd_reforcos deve ser um inteiro maior ou igual a 1.")

    if id_animal is not None:
        filtro_animal = "AND cv.id_animal = ?"
        params = (id_animal, qtd_reforcos)
    else:
        filtro_animal = ""
        params = (qtd_reforcos,)

    sql = f"""
        WITH RECURSIVE calendario_reforcos AS (
            SELECT
                cv.id_animal,
                a.nome AS animal,
                cv.nome_vacina,
                1 AS numero_reforco,
                cv.proxima_dose AS data_prevista
            FROM cartao_vacina AS cv
            JOIN animal AS a ON a.id_animal = cv.id_animal
            WHERE cv.proxima_dose IS NOT NULL
              {filtro_animal}

            UNION ALL

            SELECT
                r.id_animal,
                r.animal,
                r.nome_vacina,
                r.numero_reforco + 1,
                (r.data_prevista + INTERVAL '1 year')::DATE
            FROM calendario_reforcos AS r
            WHERE r.numero_reforco < ?
        )
        SELECT
            id_animal,
            animal,
            nome_vacina,
            numero_reforco,
            data_prevista
        FROM calendario_reforcos
        ORDER BY animal ASC, nome_vacina ASC, numero_reforco ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        cursor.close()


def ranking_e_faixas_peso(conexao):
    """Ranqueia peso por espécie com RANK() OVER e divide em 3 faixas com NTILE(3)."""
    sql = """
        SELECT
            nome,
            especie,
            peso,
            RANK() OVER (PARTITION BY especie ORDER BY peso DESC) AS rank_peso_especie,
            NTILE(3) OVER (ORDER BY peso ASC) AS faixa_porte
        FROM animal
        ORDER BY especie ASC, rank_peso_especie ASC, nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


def olap_consultas_rollup(conexao):
    """Totaliza consultas hierarquicamente via ROLLUP, GROUPING() e COALESCE()."""
    sql = """
        SELECT
            CASE
                WHEN GROUPING(cl.nome) = 1 THEN 'Todas as Clinicas'
                ELSE COALESCE(cl.nome, 'Sem Clinica')
            END AS clinica,
            CASE
                WHEN GROUPING(a.especie) = 1 THEN 'Todas as Especies'
                ELSE COALESCE(a.especie, 'Sem Especie')
            END AS especie,
            GROUPING(cl.nome) AS grp_clinica,
            GROUPING(a.especie) AS grp_especie,
            COUNT(co.id_consulta) AS total_consultas
        FROM clinica AS cl
        LEFT JOIN consulta AS co ON co.id_clinica = cl.id_clinica
        LEFT JOIN animal AS a ON a.id_animal = co.id_animal
        GROUP BY ROLLUP (cl.nome, a.especie)
        ORDER BY GROUPING(cl.nome) ASC, cl.nome ASC NULLS LAST,
                 GROUPING(a.especie) ASC, a.especie ASC NULLS LAST;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


def olap_animais_cube(conexao):
    """Cruza combinações de espécie e sexo via CUBE, GROUPING(), COALESCE() e CAST/::."""
    sql = """
        SELECT
            CASE
                WHEN GROUPING(especie) = 1 THEN 'Todas as Especies'
                ELSE COALESCE(especie, 'Nao informada')
            END AS especie,
            CASE
                WHEN GROUPING(sexo) = 1 THEN 'Todos os Sexos'
                ELSE COALESCE(sexo, 'Nao informado')
            END AS sexo,
            GROUPING(especie) AS grp_especie,
            GROUPING(sexo) AS grp_sexo,
            COUNT(*) AS total_animais,
            CAST(AVG(peso) AS NUMERIC(10, 2)) AS peso_medio,
            SUM(peso)::NUMERIC(10, 2) AS peso_total
        FROM animal
        GROUP BY CUBE (especie, sexo)
        ORDER BY GROUPING(especie) ASC, especie ASC NULLS LAST,
                 GROUPING(sexo) ASC, sexo ASC NULLS LAST;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


def buscar_resumo_animal_por_id(conexao, id_animal):
    """Busca resumo único de um animal por ID via fetchone(), ? e subconsultas escalares."""
    sql = """
        SELECT
            a.id_animal,
            a.nome,
            a.especie,
            COALESCE(a.raca, 'SRD') AS raca,
            COALESCE(a.peso, 0.00)::NUMERIC(10, 2) AS peso,
            (SELECT COUNT(*) FROM consulta AS c WHERE c.id_animal = a.id_animal) AS total_consultas,
            (SELECT COUNT(*) FROM cartao_vacina AS cv WHERE cv.id_animal = a.id_animal) AS total_vacinas
        FROM animal AS a
        WHERE a.id_animal = ?;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (id_animal,))
        return cursor.fetchone()
    finally:
        cursor.close()