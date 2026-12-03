# operations.py - Funcoes de consulta (DQL) via pyodbc

_NORM_FROM = "ãáàâéêíóôõúç"
_NORM_TO = "aaaaeeiooouc"


# 1. Buscar animais por peso minimo
def buscar_animais_por_peso(conexao, peso_minimo):
    sql = """
        SELECT nome, especie, raca, peso
        FROM animal
        WHERE peso > ?
        ORDER BY peso DESC, nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (peso_minimo,))
        return cursor.fetchall()
    finally:
        cursor.close()


search_by_weight = buscar_animais_por_peso


# 2. Listar consultas por veterinario
def list_by_vet(conexao, id_vet):
    sql = """
        SELECT c.data_de_atendimento, c.motivo, COALESCE(c.diagnostico, 'Pendente') AS diagnostico,
               a.nome AS nome_animal
        FROM consulta AS c
        INNER JOIN animal AS a ON c.id_animal = a.id_animal
        WHERE c.id_veterinario = ?
        ORDER BY c.data_de_atendimento DESC, c.horario DESC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (id_vet,))
        return cursor.fetchall()
    finally:
        cursor.close()


# 3. Listar atendimentos completos
def listar_atendimentos_completos(conexao, id_clinica=None):
    filtro = "WHERE c.id_clinica = ?" if id_clinica is not None else ""
    params = (id_clinica,) if id_clinica is not None else ()
    sql = f"""
        SELECT
            c.id_consulta,
            c.data_de_atendimento,
            c.horario,
            c.status,
            COALESCE(c.diagnostico, 'Pendente') AS diagnostico,
            a.nome AS nome_animal,
            COALESCE(v.nome, 'Veterinario nao atribuido/removido') AS nome_veterinario,
            cl.nome AS nome_clinica
        FROM consulta AS c
        INNER JOIN animal AS a ON c.id_animal = a.id_animal
        INNER JOIN clinica AS cl ON c.id_clinica = cl.id_clinica
        LEFT JOIN veterinario AS v ON c.id_veterinario = v.id_veterinario
        {filtro}
        ORDER BY c.data_de_atendimento DESC, c.horario DESC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        cursor.close()


# 4. Listar animais com ou sem consultas (LEFT OUTER JOIN)
def listar_animais_com_ou_sem_consultas(conexao):
    sql = """
        SELECT
            a.nome AS animal,
            a.especie,
            c.data_de_atendimento,
            COALESCE(c.motivo, 'Sem consulta registrada') AS motivo
        FROM animal AS a
        LEFT OUTER JOIN consulta AS c ON a.id_animal = c.id_animal
        ORDER BY a.nome ASC, c.data_de_atendimento DESC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 5. Listar animais e prontuarios (NATURAL JOIN)
def listar_animais_prontuario_natural_join(conexao):
    sql = """
        SELECT
            a.id_animal,
            a.nome AS animal,
            a.especie,
            p.historico_saude,
            COALESCE(p.alergias, 'Sem alergias registradas') AS alergias
        FROM animal AS a
        NATURAL JOIN (
            SELECT id_animal, historico_saude, alergias
            FROM prontuario
        ) AS p
        ORDER BY a.nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 6. Contar consultas por clinica
def consultas_por_clinica(conexao):
    sql = """
        SELECT cl.id_clinica, cl.nome, COUNT(c.id_consulta) AS total_consultas
        FROM clinica AS cl
        LEFT JOIN consulta AS c ON cl.id_clinica = c.id_clinica
        GROUP BY cl.id_clinica, cl.nome
        ORDER BY total_consultas DESC, cl.nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 7. Buscar animais vacinados por nome da vacina
def find_vaccinated_animals(conexao, nome_vacina):
    sql = """
        SELECT nome, especie
        FROM animal
        WHERE id_animal IN (
            SELECT id_animal
            FROM cartao_vacina
            WHERE nome_vacina ILIKE ?
        )
        ORDER BY nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (nome_vacina,))
        return cursor.fetchall()
    finally:
        cursor.close()


# Alias retrocompatível (reports.py antigo usava 'find_vaccined_animals')
find_vaccined_animals = find_vaccinated_animals


# 8. Listar contatos unificados (UNION)
def unified_contact_list(conexao):
    sql = """
        SELECT nome, telefone, 'Cliente' AS origem
        FROM cliente
        UNION
        SELECT nome, telefone, 'Veterinario' AS origem
        FROM veterinario
        ORDER BY nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 9. Buscar animais por faixa de peso (BETWEEN)
def buscar_animais_faixa_peso(conexao, peso_min, peso_max):
    sql = """
        SELECT nome, especie, peso
        FROM animal
        WHERE peso BETWEEN ? AND ?
        ORDER BY peso ASC, nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (peso_min, peso_max))
        return cursor.fetchall()
    finally:
        cursor.close()


# 10. Somar peso total de animais por cliente
def peso_total_por_cliente(conexao):
    sql = """
        SELECT c.nome AS nome_cliente, SUM(a.peso) AS peso_total_animais
        FROM cliente AS c
        JOIN animal AS a ON c.id_cliente = a.id_cliente
        GROUP BY c.id_cliente, c.nome
        ORDER BY peso_total_animais DESC, c.nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 11. Listar especies distintas atendidas
def listar_especies_atendidas(conexao):
    sql = """
        SELECT DISTINCT a.especie
        FROM animal AS a
        JOIN consulta AS c ON c.id_animal = a.id_animal
        ORDER BY a.especie ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 12. Buscar animais por trecho do nome (ILIKE)
def buscar_animais_por_nome(conexao, trecho_nome):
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


# 13. Buscar animais por prefixo do nome (LIKE)
def buscar_animais_por_prefixo_like(conexao, prefixo):
    sql = """
        SELECT nome, especie, raca
        FROM animal
        WHERE nome LIKE ?
        ORDER BY nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (f"{prefixo}%",))
        return cursor.fetchall()
    finally:
        cursor.close()


# 14. Calcular peso medio por especie (AVG)
def peso_medio_por_especie(conexao):
    sql = f"""
        SELECT
            CASE
                WHEN TRANSLATE(LOWER(especie), '{_NORM_FROM}', '{_NORM_TO}') = 'cao' THEN 'Cão'
                ELSE especie
            END AS especie_normalizada,
            CAST(AVG(peso) AS NUMERIC(10, 2)) AS peso_medio
        FROM animal
        GROUP BY especie_normalizada
        ORDER BY peso_medio DESC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 15. Listar animais com ordenacao composta (ASC e DESC)
def listar_animais_ordenacao_composta(conexao):
    sql = """
        SELECT nome, especie, peso
        FROM animal
        ORDER BY peso ASC, nome DESC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 16. Listar especies com quantidade minima de animais (HAVING)
def especies_com_minimo_animais(conexao, minimo=2):
    sql = f"""
        SELECT
            CASE
                WHEN TRANSLATE(LOWER(especie), '{_NORM_FROM}', '{_NORM_TO}') = 'cao' THEN 'Cão'
                ELSE especie
            END AS especie_normalizada,
            COUNT(*) AS total,
            CAST(AVG(peso) AS NUMERIC(10, 2)) AS peso_medio
        FROM animal
        GROUP BY especie_normalizada
        HAVING COUNT(*) > ?
        ORDER BY total DESC, especie_normalizada ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (minimo,))
        return cursor.fetchall()
    finally:
        cursor.close()


# 17. Listar todas as especies com repeticao (SELECT ALL)
def listar_todas_especies_all(conexao):
    sql = """
        SELECT ALL especie
        FROM animal
        ORDER BY especie ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 18. Filtrar animais com operadores logicos compostos
def filtrar_animais_composto(conexao, inicial1="L", inicial2="T", peso_minimo=5.0, especie_excluida="Ave"):
    sql = """
        SELECT nome, especie, peso
        FROM animal
        WHERE (nome ILIKE ? OR nome ILIKE ?)
          AND NOT (peso < ?)
          AND especie <> ?
        ORDER BY peso DESC, nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (f"{inicial1}%", f"{inicial2}%", peso_minimo, especie_excluida))
        return cursor.fetchall()
    finally:
        cursor.close()


# 19. Listar prontuarios filtrando alergias (IS NULL / IS NOT NULL)
def listar_prontuarios_por_alergia(conexao, com_alergia=True):
    condicao = "p.alergias IS NOT NULL" if com_alergia else "p.alergias IS NULL"
    sql = f"""
        SELECT a.nome AS animal, p.alergias
        FROM animal AS a
        JOIN prontuario AS p USING (id_animal)
        WHERE {condicao}
        ORDER BY a.nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 20. Comparar INNER, LEFT, RIGHT e FULL OUTER JOIN por periodo
def comparar_joins_clinica_consulta(conexao, tipo_join="LEFT", data_inicio="2025-05-01", data_fim="2025-05-31"):
    tipos_validos = {
        "INNER": "INNER JOIN",
        "LEFT": "LEFT OUTER JOIN",
        "RIGHT": "RIGHT OUTER JOIN",
        "FULL": "FULL OUTER JOIN",
    }
    chave = str(tipo_join).strip().upper()
    if chave not in tipos_validos:
        raise ValueError("Tipo de JOIN inválido. Use: INNER, LEFT, RIGHT ou FULL.")
    clausula_join = tipos_validos[chave]

    sql = f"""
        SELECT cl.nome AS clinica, c.id_consulta, c.data_de_atendimento
        FROM clinica AS cl
        {clausula_join} consulta AS c
            ON cl.id_clinica = c.id_clinica
           AND c.data_de_atendimento BETWEEN ? AND ?
        ORDER BY cl.nome ASC NULLS LAST, c.id_consulta ASC NULLS LAST;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (data_inicio, data_fim))
        return cursor.fetchall()
    finally:
        cursor.close()


# 21. Combinar clinicas e veterinarios (CROSS JOIN)
def combinar_clinicas_veterinarios_cross_join(conexao):
    sql = """
        SELECT cl.nome AS clinica, v.nome AS veterinario
        FROM clinica AS cl
        CROSS JOIN veterinario AS v
        ORDER BY cl.nome ASC, v.nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 22. Resumo estatistico de peso por especie
def resumo_peso_por_especie(conexao, peso_min, peso_max, minimo_animais):
    sql = f"""
        SELECT
            CASE
                WHEN TRANSLATE(LOWER(especie), '{_NORM_FROM}', '{_NORM_TO}') = 'cao' THEN 'Cão'
                ELSE especie
            END AS especie_normalizada,
            COUNT(*)  AS total_animais,
            MIN(peso) AS menor_peso,
            MAX(peso) AS maior_peso,
            AVG(peso) AS peso_medio
        FROM animal
        WHERE peso BETWEEN ? AND ?
        GROUP BY especie_normalizada
        HAVING COUNT(*) >= ?
        ORDER BY total_animais DESC, especie_normalizada ASC;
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


# 24. Animais com consulta e sem vacina (EXCEPT)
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


# 25. Animais sem consulta (NOT IN)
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


# 26. Animais acima do peso da especie (ALL / SOME / ANY)
def animais_acima_peso_especie(conexao, especie, modo="ALL"):
    """Lista animais com peso maior que ALL ou SOME/ANY da espécie informada."""
    modo_normalizado = str(modo).strip().upper()
    operadores_validos = {"ALL": "ALL", "SOME": "SOME", "ANY": "ANY"}
    if modo_normalizado not in operadores_validos:
        raise ValueError("Modo inválido. Use 'ALL', 'SOME' ou 'ANY'.")
    quantificador = operadores_validos[modo_normalizado]

    sql = f"""
        WITH filtro_especie AS (
            SELECT TRANSLATE(LOWER(?), '{_NORM_FROM}', '{_NORM_TO}') AS esp_norm
        )
        SELECT nome, especie, peso
        FROM animal
        WHERE peso > {quantificador} (
            SELECT a2.peso
            FROM animal AS a2
            CROSS JOIN filtro_especie AS f
            WHERE TRANSLATE(LOWER(a2.especie), '{_NORM_FROM}', '{_NORM_TO}') = f.esp_norm
              AND a2.peso IS NOT NULL
        )
        ORDER BY peso DESC, nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (especie,))
        return cursor.fetchall()
    finally:
        cursor.close()


# 27. Clientes com animal vacinado (EXISTS)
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


# 28. Animais sem vacina (NOT EXISTS)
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


# 29. Clientes sem repeticao de especie (equivalente UNIQUE)
def clientes_com_especies_unicas(conexao):
    """Equivalente PostgreSQL ao predicado UNIQUE: tutores sem espécie repetida."""
    sql = """
        SELECT c.id_cliente, c.nome
        FROM cliente AS c
        WHERE NOT EXISTS (
            SELECT 1
            FROM animal AS a
            WHERE a.id_cliente = c.id_cliente
            GROUP BY TRANSLATE(LOWER(a.especie), '{_NORM_FROM}', '{_NORM_TO}')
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


# 30. Comparar peso de cada animal com a media geral (subconsulta escalar)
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


# 31. Resumo de animais por tutor (subconsulta no FROM)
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


# 32. Resumo de consultas e vacinas por animal (WITH / CTE)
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


# 33. Projetar reforcos anuais de vacinas (WITH RECURSIVE)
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


# 34. Ranking de peso por especie e faixas de porte (RANK e NTILE)
def ranking_e_faixas_peso(conexao):
    """Ranqueia peso por espécie com RANK() OVER e divide em 3 faixas com NTILE(3)."""
    sql = """
        SELECT
            nome,
            especie,
            peso,
            RANK() OVER (
                PARTITION BY TRANSLATE(LOWER(especie), '{_NORM_FROM}', '{_NORM_TO}')
                ORDER BY peso DESC
            ) AS rank_peso_especie,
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


# 35. Total de consultas hierarquico (ROLLUP)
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


# 36. Cruzamento especie x sexo (CUBE)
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


# 37. Buscar resumo individual de um animal por ID (fetchone)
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


# 38. Listar agendamentos via view vw_agendamentos_resumo
def listar_agendamentos_view(conexao, id_clinica=None):
    filtro = "WHERE id_clinica = ?" if id_clinica is not None else ""
    params = (id_clinica,) if id_clinica is not None else ()
    sql = f"""
        SELECT id_consulta, data_de_atendimento, horario, status, motivo,
               diagnostico, animal, veterinario, clinica
        FROM vw_agendamentos_resumo
        {filtro}
        ORDER BY data_de_atendimento DESC, horario DESC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        cursor.close()


# 39. Listar prontuarios via view vw_prontuario_resumido
def listar_prontuarios_resumidos(conexao):
    sql = """
        SELECT id_prontuario, id_animal, nome, animal, especie,
               alergias, historico_saude, observacoes
        FROM vw_prontuario_resumido
        ORDER BY animal ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 40. Listar constraints CHECK ativas
def listar_constraints_check(conexao):
    sql = """
        SELECT
            conname                   AS nome_constraint,
            conrelid::regclass::text  AS tabela,
            pg_get_constraintdef(oid) AS definicao
        FROM pg_constraint
        WHERE contype = 'c'
          AND connamespace = 'public'::regnamespace
        ORDER BY conrelid::regclass::text, conname;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 41. Listar triggers ativos no banco
def listar_triggers_banco(conexao):
    sql = """
        SELECT
            tgname                   AS nome_trigger,
            tgrelid::regclass::text  AS tabela,
            proname                  AS funcao
        FROM pg_trigger t
        JOIN pg_proc p ON t.tgfoid = p.oid
        WHERE NOT tgisinternal
        ORDER BY tgname;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 42. Buscar veterinarios por padrao de CRMV (LIKE '_' e funcoes de texto)
def buscar_veterinarios_padrao_crmv(conexao, padrao="CRMV-TO ____"):
    sql = """
        SELECT
            UPPER(TRIM(v.nome))                        AS veterinario_maiusculo,
            LOWER(COALESCE(v.especialidade, 'geral'))  AS especialidade_minuscula,
            v.crmv,
            SUBSTRING(v.crmv FROM 6 FOR 2)             AS uf_crmv,
            REPLACE(COALESCE(v.telefone, ''), '-', '') AS telefone_sem_hifen,
            LENGTH(TRIM(v.nome))                       AS tamanho_nome
        FROM veterinario AS v
        WHERE v.crmv LIKE ?
        ORDER BY v.nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql, (padrao,))
        return cursor.fetchall()
    finally:
        cursor.close()


# 43. Calcular idade dos animais (AGE, EXTRACT, DATE_PART)
def relatorio_idade_animais(conexao):
    sql = """
        SELECT
            a.nome,
            a.especie,
            a.data_de_nascimento,
            EXTRACT(YEAR FROM AGE(CURRENT_DATE, a.data_de_nascimento))::INTEGER AS idade_anos,
            DATE_PART('month', AGE(CURRENT_DATE, a.data_de_nascimento))::INTEGER AS idade_meses_extras
        FROM animal AS a
        WHERE a.data_de_nascimento IS NOT NULL
        ORDER BY idade_anos DESC, a.nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 44. Agrupar consultas por mes e clinica (DATE_TRUNC)
def relatorio_consultas_por_mes(conexao):
    sql = """
        SELECT
            DATE_TRUNC('month', c.data_de_atendimento)::DATE AS mes_referencia,
            EXTRACT(YEAR FROM c.data_de_atendimento)::INTEGER AS ano,
            cl.nome AS clinica,
            COUNT(c.id_consulta) AS total_consultas,
            NOW()::DATE AS data_geracao
        FROM consulta AS c
        JOIN clinica AS cl ON cl.id_clinica = c.id_clinica
        GROUP BY mes_referencia, ano, cl.nome
        ORDER BY mes_referencia DESC, cl.nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 45. Consolidar carteira vacinal por animal (STRING_AGG e ARRAY_AGG)
def carteira_vacinal_consolidada(conexao):
    sql = """
        SELECT
            a.id_animal,
            a.nome AS animal,
            COALESCE(
                NULLIF(STRING_AGG(cv.nome_vacina, ', ' ORDER BY cv.data_aplicacao), ''),
                'Sem vacinas registradas'
            ) AS vacinas_texto,
            COALESCE(
                ARRAY_AGG(cv.nome_vacina ORDER BY cv.data_aplicacao) FILTER (WHERE cv.id_vacina IS NOT NULL),
                ARRAY[]::VARCHAR[]
            )::TEXT AS vacinas_array
        FROM animal AS a
        LEFT JOIN cartao_vacina AS cv ON cv.id_animal = a.id_animal
        GROUP BY a.id_animal, a.nome
        ORDER BY a.nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 46. Linha do tempo de consultas (ROW_NUMBER, DENSE_RANK, LAG, LEAD)
def historico_consultas_janela_avancada(conexao):
    sql = """
        SELECT
            a.nome AS animal,
            c.data_de_atendimento,
            COALESCE(v.nome, 'Veterinario nao atribuido/removido') AS veterinario,
            ROW_NUMBER() OVER (PARTITION BY c.id_animal ORDER BY c.data_de_atendimento ASC, c.id_consulta ASC) AS ordem_consulta,
            DENSE_RANK() OVER (ORDER BY a.peso DESC) AS dense_rank_peso,
            LAG(c.data_de_atendimento) OVER (PARTITION BY c.id_animal ORDER BY c.data_de_atendimento ASC, c.id_consulta ASC) AS consulta_anterior,
            LEAD(c.data_de_atendimento) OVER (PARTITION BY c.id_animal ORDER BY c.data_de_atendimento ASC, c.id_consulta ASC) AS proxima_consulta
        FROM consulta AS c
        JOIN animal AS a ON a.id_animal = c.id_animal
        LEFT JOIN veterinario AS v ON v.id_veterinario = c.id_veterinario
        ORDER BY a.nome ASC, c.data_de_atendimento ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


# 47. Comparar limites de peso e datas (GREATEST e LEAST)
def proximos_eventos_animais_extremos(conexao):
    sql = """
        SELECT
            a.nome AS animal,
            a.peso,
            LEAST(a.peso, 25.00)       AS peso_teto_25kg,
            GREATEST(a.peso, 5.00)     AS peso_piso_5kg,
            MAX(c.data_de_atendimento) AS ultima_consulta,
            MIN(cv.proxima_dose)       AS proxima_vacina,
            GREATEST(MAX(c.data_de_atendimento), MIN(cv.proxima_dose)) AS evento_mais_distante
        FROM animal AS a
        LEFT JOIN consulta AS c ON c.id_animal = a.id_animal
        LEFT JOIN cartao_vacina AS cv ON cv.id_animal = a.id_animal
        GROUP BY a.id_animal, a.nome, a.peso
        ORDER BY a.nome ASC;
    """
    cursor = conexao.cursor()
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()
