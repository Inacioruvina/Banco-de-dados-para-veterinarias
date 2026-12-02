-- =============================================================================
-- queries.sql  |  Exemplos de consultas SQL (16 cláusulas exigidas)
-- Banco de dados: veterinaria_db (PostgreSQL)
-- =============================================================================

-- ─────────────────────────────────────────────────────────────────────────────
-- 1. INNER JOIN
--    Junção entre consulta, animal e veterinario para listar
--    os atendimentos realizados.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT
    c.horario,
    c.diagnostico,
    a.nome AS nome_animal,
    v.nome AS nome_veterinario
FROM consulta AS c
INNER JOIN animal AS a ON c.id_animal = a.id_animal
INNER JOIN veterinario AS v ON c.id_veterinario = v.id_veterinario;


-- ─────────────────────────────────────────────────────────────────────────────
-- 2. OUTER JOIN (LEFT OUTER JOIN)
--    Lista todos os animais, incluindo aqueles que nunca consultaram.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT
    a.nome AS animal,
    a.especie,
    c.data_de_atendimento,
    c.motivo
FROM animal AS a
LEFT OUTER JOIN consulta AS c ON a.id_animal = c.id_animal;


-- ─────────────────────────────────────────────────────────────────────────────
---- 3. NATURAL JOIN
--    NATURAL JOIN compara id_animal e nome, pois as duas tabelas têm essas colunas em comum.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT
    a.nome AS animal,
    a.especie,
    p.historico_saude,
    p.alergias
FROM animal AS a
NATURAL JOIN prontuario AS p;


-- ─────────────────────────────────────────────────────────────────────────────
-- 4. INTERSECT (INTERSECTION)
--    Animais que possuem consulta E também possuem vacina registrada.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT id_animal
FROM consulta
INTERSECT
SELECT id_animal
FROM cartao_vacina;


-- ─────────────────────────────────────────────────────────────────────────────
-- 5. CHECK
--    Demonstrado no schema (ddl_schema.sql). Exemplos aplicados:
--      - chk_animal_especie: especie IN ('Cão','Cao','Gato','Ave',...)
--      - chk_animal_peso:    peso > 0
--      - chk_animal_sexo:    sexo IN ('M','F','Macho','Fêmea','Femea')
--      - chk_vacina_dose:    numero_da_dose > 0
--    Consulta que lista as constraints CHECK ativas no banco:
-- ─────────────────────────────────────────────────────────────────────────────
SELECT
    conname         AS nome_constraint,
    conrelid::regclass AS tabela,
    pg_get_constraintdef(oid) AS definicao
FROM pg_constraint
WHERE contype = 'c'
  AND connamespace = 'public'::regnamespace
ORDER BY conrelid::regclass::text, conname;


-- ─────────────────────────────────────────────────────────────────────────────
-- 6. LIKE
--    Busca animais cujo nome começa com a letra 'L'.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT nome, especie, raca
FROM animal
WHERE nome LIKE 'L%';


-- ─────────────────────────────────────────────────────────────────────────────
-- 7. BETWEEN
--    Relatório de animais na faixa de peso de 5 a 30 kg.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT nome, especie, peso
FROM animal
WHERE peso BETWEEN 5 AND 30
ORDER BY peso ASC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 8. TRIGGER
--    Definida no arquivo sql/automation.sql:
--      - Função: fn_atualizar_prontuario_vacina()
--      - Trigger: trg_atualiza_prontuario_vacina
--    Ação: ao inserir uma vacina em cartao_vacina, o trigger concatena
--    o nome da vacina ao campo historico_saude do prontuario do animal.
--    Consulta para verificar que o trigger existe:
-- ─────────────────────────────────────────────────────────────────────────────
SELECT
    tgname       AS nome_trigger,
    tgrelid::regclass AS tabela,
    proname      AS funcao
FROM pg_trigger t
JOIN pg_proc p ON t.tgfoid = p.oid
WHERE NOT tgisinternal
ORDER BY tgname;


-- ─────────────────────────────────────────────────────────────────────────────
-- 9. DISTINCT
--    Lista de espécies distintas que já foram atendidas em consulta.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT DISTINCT a.especie
FROM animal AS a
JOIN consulta AS c ON c.id_animal = a.id_animal
ORDER BY a.especie ASC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 10. ASSERTION (nota explicativa)
--    O padrão SQL define ASSERTION como restrições globais ao schema.
--    O PostgreSQL NÃO implementa CREATE ASSERTION.
--    A alternativa equivalente são constraints CHECK em nível de tabela
--    (seção 5 acima) e triggers (seção 8 acima) para validações complexas.
--    Exemplo conceitual (sintaxe padrão SQL, NÃO suportada pelo PostgreSQL):
--
--    CREATE ASSERTION chk_peso_positivo
--    CHECK (NOT EXISTS (SELECT 1 FROM animal WHERE peso <= 0));
--
--    No nosso schema isso é garantido por:
--      ALTER TABLE animal ADD CONSTRAINT chk_animal_peso CHECK (peso > 0);
-- ─────────────────────────────────────────────────────────────────────────────


-- ─────────────────────────────────────────────────────────────────────────────
-- 11. SUB QUERY (subconsulta com IN)
--    Animais vacinados com a vacina 'Anti-Rabica'.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT nome, especie
FROM animal
WHERE id_animal IN (
    SELECT id_animal
    FROM cartao_vacina
    WHERE nome_vacina = 'Anti-Rabica'
);


-- ─────────────────────────────────────────────────────────────────────────────
-- 12. AVG (média de peso agrupada por espécie)
--    Calcula o peso médio por espécie.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT especie, AVG(peso) AS peso_medio
FROM animal
GROUP BY especie
ORDER BY peso_medio DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 13. SUM (soma do peso total acumulado por cliente)
--    Peso total dos animais de cada cliente.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT c.nome AS nome_cliente, SUM(a.peso) AS peso_total_animais
FROM cliente AS c
JOIN animal AS a ON c.id_cliente = a.id_cliente
GROUP BY c.id_cliente, c.nome
ORDER BY peso_total_animais DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 14. COUNT (contagem total de consultas por clínica)
--    Total de consultas realizadas em cada clínica.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT cl.nome AS nome_clinica, COUNT(c.id_consulta) AS total_consultas
FROM clinica AS cl
LEFT JOIN consulta AS c ON cl.id_clinica = c.id_clinica
GROUP BY cl.id_clinica, cl.nome
ORDER BY total_consultas DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 15. ORDER BY (ordenação ASC e DESC)
--    Lista animais ordenados por peso crescente e nome decrescente.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT nome, especie, peso
FROM animal
ORDER BY peso ASC, nome DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 16. GROUP BY com HAVING
--    Espécies que possuem mais de 2 animais cadastrados,
--    com contagem e peso médio.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT especie, COUNT(*) AS total, AVG(peso) AS peso_medio
FROM animal
GROUP BY especie
HAVING COUNT(*) > 2;

-- 17. SELECT ALL
-- Lista a espécie de cada animal, mantendo os valores repetidos.
SELECT ALL especie
FROM animal
ORDER BY especie ASC;

-- 18. Filtro por nome, peso e espécie
SELECT nome, especie, peso
FROM animal
WHERE (nome ILIKE 'l%' OR nome ILIKE 't%')
  AND NOT (peso < 5)
  AND especie <> 'Ave'
ORDER BY peso DESC, nome ASC;

-- 19. Prontuários sem alergia registrada
SELECT a.nome AS animal, p.alergias
FROM animal AS a
JOIN prontuario AS p USING (id_animal)
WHERE p.alergias IS NULL
ORDER BY a.nome;

-- 20. Prontuários com alergia registrada
SELECT a.nome AS animal, p.alergias
FROM animal AS a
JOIN prontuario AS p USING (id_animal)
WHERE p.alergias IS NOT NULL
ORDER BY a.nome;

-- 21. Comparação entre INNER, LEFT, RIGHT e FULL JOIN
-- A condição de junção só associa às clínicas as consultas de maio de 2025.

-- INNER JOIN: mostra apenas as correspondências.
SELECT cl.nome AS clinica, c.id_consulta, c.data_de_atendimento
FROM clinica AS cl
INNER JOIN consulta AS c
    ON cl.id_clinica = c.id_clinica
   AND c.data_de_atendimento BETWEEN DATE '2025-05-01' AND DATE '2025-05-31'
ORDER BY cl.nome, c.id_consulta;

-- LEFT OUTER JOIN: mantém todas as clínicas.
SELECT cl.nome AS clinica, c.id_consulta, c.data_de_atendimento
FROM clinica AS cl
LEFT OUTER JOIN consulta AS c
    ON cl.id_clinica = c.id_clinica
   AND c.data_de_atendimento BETWEEN DATE '2025-05-01' AND DATE '2025-05-31'
ORDER BY cl.nome, c.id_consulta;

-- RIGHT OUTER JOIN: mantém todas as consultas.
SELECT cl.nome AS clinica, c.id_consulta, c.data_de_atendimento
FROM clinica AS cl
RIGHT OUTER JOIN consulta AS c
    ON cl.id_clinica = c.id_clinica
   AND c.data_de_atendimento BETWEEN DATE '2025-05-01' AND DATE '2025-05-31'
ORDER BY cl.nome, c.id_consulta;

-- FULL OUTER JOIN: mantém as linhas dos dois lados.
SELECT cl.nome AS clinica, c.id_consulta, c.data_de_atendimento
FROM clinica AS cl
FULL OUTER JOIN consulta AS c
    ON cl.id_clinica = c.id_clinica
   AND c.data_de_atendimento BETWEEN DATE '2025-05-01' AND DATE '2025-05-31'
ORDER BY cl.nome, c.id_consulta;

-- 22. CROSS JOIN: combina cada clínica com cada veterinário
SELECT cl.nome AS clinica, v.nome AS veterinario
FROM clinica AS cl
CROSS JOIN veterinario AS v
ORDER BY cl.nome, v.nome;

-- 23. Resumo de peso por espécie
SELECT especie,
       COUNT(*) AS total_animais,
       MIN(peso) AS menor_peso,
       MAX(peso) AS maior_peso,
       AVG(peso) AS peso_medio
FROM animal
WHERE peso BETWEEN 5 AND 30
GROUP BY especie
HAVING COUNT(*) >= 2
ORDER BY total_animais DESC, especie ASC;


-- =============================================================================
-- PARTE INTEGRANTE 3: CONJUNTOS, SUBCONSULTAS, JANELA E OLAP
-- =============================================================================

-- ─────────────────────────────────────────────────────────────────────────────
-- 24. UNION
--     Agenda unificada de contatos de clientes e veterinários com coluna de
--     origem, eliminando duplicatas (UNION ALL manteria repetidos).
-- ─────────────────────────────────────────────────────────────────────────────
SELECT nome, telefone, 'Cliente' AS origem
FROM cliente
UNION
SELECT nome, telefone, 'Veterinario' AS origem
FROM veterinario
ORDER BY nome ASC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 25. EXCEPT (Diferença de conjuntos; INTERSECT já está na seção 4)
--     IDs de animais que tiveram consulta, mas não têm vacina registrada.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT id_animal
FROM consulta
EXCEPT
SELECT id_animal
FROM cartao_vacina
ORDER BY id_animal ASC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 26. NOT IN (Subconsulta)
--     Animais que nunca realizaram consulta.
--     IMPORTANTE: filtrar IS NOT NULL na subconsulta evita que um NULL
--     anule todo o resultado de NOT IN (lógica de três valores do SQL).
-- ─────────────────────────────────────────────────────────────────────────────
SELECT id_animal, nome, especie
FROM animal
WHERE id_animal NOT IN (
    SELECT id_animal
    FROM consulta
    WHERE id_animal IS NOT NULL
)
ORDER BY nome ASC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 27. SOME / ANY (Subconsulta comparativa)
--     Animais com peso maior que pelo menos um cão cadastrado.
--     No PostgreSQL, SOME e ANY são sinônimos exatos.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT nome, especie, peso
FROM animal
WHERE peso > SOME (
    SELECT peso
    FROM animal
    WHERE especie = 'Cao'
      AND peso IS NOT NULL
)
ORDER BY peso ASC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 28. ALL (Subconsulta comparativa)
--     Animais com peso maior que TODOS os gatos cadastrados.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT nome, especie, peso
FROM animal
WHERE peso > ALL (
    SELECT peso
    FROM animal
    WHERE especie = 'Gato'
      AND peso IS NOT NULL
)
ORDER BY peso DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 29. EXISTS (Subconsulta correlacionada)
--     Clientes que possuem pelo menos um animal com vacina registrada.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT c.id_cliente, c.nome, c.telefone
FROM cliente AS c
WHERE EXISTS (
    SELECT 1
    FROM animal AS a
    JOIN cartao_vacina AS cv ON cv.id_animal = a.id_animal
    WHERE a.id_cliente = c.id_cliente
)
ORDER BY c.nome ASC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 30. NOT EXISTS (Subconsulta correlacionada)
--     Animais que ainda não possuem nenhuma vacina registrada.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT a.id_animal, a.nome, a.especie
FROM animal AS a
WHERE NOT EXISTS (
    SELECT 1
    FROM cartao_vacina AS cv
    WHERE cv.id_animal = a.id_animal
)
ORDER BY a.nome ASC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 31. UNIQUE (Predicado de subconsulta — nota + equivalente PostgreSQL)
--     O PostgreSQL NÃO implementa o predicado padrão SQL "WHERE UNIQUE (SELECT ...)"
--     (suporta apenas a constraint UNIQUE em tabela, como uq_cliente_cpf e
--     uq_veterinario_crmv em ddl_schema.sql).
--     A consulta abaixo implementa o equivalente em PostgreSQL:
--     clientes cujos animais não repetem espécie (todas as espécies são únicas).
-- ─────────────────────────────────────────────────────────────────────────────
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


-- ─────────────────────────────────────────────────────────────────────────────
-- 32. Subconsulta escalar no SELECT + CAST() e ::
--     Compara o peso de cada animal com a média geral do rebanho/plantel.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT
    nome,
    especie,
    peso,
    CAST((SELECT AVG(peso) FROM animal) AS NUMERIC(10, 2)) AS media_geral,
    (peso - (SELECT AVG(peso) FROM animal))::NUMERIC(10, 2) AS diferenca_media
FROM animal
ORDER BY peso DESC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 33. Subconsulta no FROM (Tabela derivada)
--     Agrupa estatísticas de animais por tutor antes de juntar com cliente.
-- ─────────────────────────────────────────────────────────────────────────────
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
ORDER BY resumo.qtd_animais DESC, c.nome ASC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 34. WITH (CTE - Common Table Expression) + COALESCE()
--     Consolida o total de consultas e vacinas por animal em CTEs separadas.
-- ─────────────────────────────────────────────────────────────────────────────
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


-- ─────────────────────────────────────────────────────────────────────────────
-- 35. WITH RECURSIVE
--     Projeta recursivamente os próximos 3 reforços anuais de vacinas
--     a partir de proxima_dose (quando informada).
-- ─────────────────────────────────────────────────────────────────────────────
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

    UNION ALL

    SELECT
        r.id_animal,
        r.animal,
        r.nome_vacina,
        r.numero_reforco + 1,
        (r.data_prevista + INTERVAL '1 year')::DATE
    FROM calendario_reforcos AS r
    WHERE r.numero_reforco < 3
)
SELECT
    id_animal,
    animal,
    nome_vacina,
    numero_reforco,
    data_prevista
FROM calendario_reforcos
ORDER BY animal ASC, nome_vacina ASC, numero_reforco ASC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 36. Funções de Janela — RANK() OVER (...) e NTILE(...)
--     Ranqueia o peso dentro de cada espécie e divide os animais em 3 faixas
--     (tercis) de porte sem colapsar as linhas como faz o GROUP BY.
-- ─────────────────────────────────────────────────────────────────────────────
SELECT
    nome,
    especie,
    peso,
    RANK() OVER (PARTITION BY especie ORDER BY peso DESC) AS rank_peso_especie,
    NTILE(3) OVER (ORDER BY peso ASC) AS faixa_porte
FROM animal
ORDER BY especie ASC, rank_peso_especie ASC, nome ASC;


-- ─────────────────────────────────────────────────────────────────────────────
-- 37. OLAP — ROLLUP com GROUPING() e COALESCE()
--     Total de consultas hierárquico: (Clínica, Espécie) -> (Clínica) -> Geral.
--     GROUPING(col) = 1 indica linha de subtotal/total gerado pelo ROLLUP.
-- ─────────────────────────────────────────────────────────────────────────────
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


-- ─────────────────────────────────────────────────────────────────────────────
-- 38. OLAP — CUBE com GROUPING(), COALESCE(), CAST() e ::
--     Gera todas as combinações de agrupamento entre espécie e sexo:
--     (especie, sexo), (especie), (sexo) e total geral ().
-- ─────────────────────────────────────────────────────────────────────────────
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

-- =============================================================================
-- FIM — Consultas base (1-23) + Consultas avançadas Integrante 3 (24-38)
-- =============================================================================
