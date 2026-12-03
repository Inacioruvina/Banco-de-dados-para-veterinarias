-- automation.sql - Views, trigger, procedure e roles

-- 1. View de resumo de agendamentos
DROP VIEW IF EXISTS vw_agendamentos_resumo;
CREATE VIEW vw_agendamentos_resumo AS
SELECT
    c.id_consulta,
    c.data_de_atendimento,
    c.horario,
    c.status,
    c.motivo,
    COALESCE(c.diagnostico, 'Pendente') AS diagnostico,
    an.nome AS animal,
    COALESCE(v.nome, 'Veterinario nao atribuido/removido') AS veterinario,
    cl.nome AS clinica,
    c.id_clinica,
    c.id_veterinario
FROM consulta c
JOIN animal      an ON c.id_animal      = an.id_animal
LEFT JOIN veterinario v  ON c.id_veterinario = v.id_veterinario
JOIN clinica     cl ON c.id_clinica     = cl.id_clinica;

-- 2. View de prontuario resumido
DROP VIEW IF EXISTS vw_prontuario_resumido;
CREATE VIEW vw_prontuario_resumido AS
SELECT
    p.id_prontuario,
    p.id_animal,
    p.nome,
    a.nome AS animal,
    a.especie,
    COALESCE(NULLIF(TRIM(p.alergias), ''), 'Nenhuma alergia registrada') AS alergias,
    COALESCE(NULLIF(TRIM(p.historico_saude), ''), 'Sem historico registrado') AS historico_saude,
    COALESCE(NULLIF(TRIM(p.observacoes), ''), 'Sem observacoes') AS observacoes
FROM prontuario p
JOIN animal a ON a.id_animal = p.id_animal;

-- 3. Trigger para anexar vacina ao prontuario
CREATE OR REPLACE FUNCTION fn_atualizar_prontuario_vacina()
RETURNS TRIGGER AS $$
DECLARE
    v_nome_animal VARCHAR(128);
BEGIN
    UPDATE prontuario
    SET historico_saude = CONCAT_WS(
        ' | ',
        NULLIF(TRIM(historico_saude), ''),
        'Vacina: ' || NEW.nome_vacina
    )
    WHERE id_animal = NEW.id_animal;

    IF NOT FOUND THEN
        SELECT nome INTO v_nome_animal
        FROM animal
        WHERE id_animal = NEW.id_animal;

        INSERT INTO prontuario (nome, historico_saude, id_animal)
        VALUES (
            'Prontuario ' || COALESCE(v_nome_animal, 'Animal #' || NEW.id_animal),
            'Vacina: ' || NEW.nome_vacina,
            NEW.id_animal
        );
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_atualiza_prontuario_vacina ON cartao_vacina;
CREATE TRIGGER trg_atualiza_prontuario_vacina
AFTER INSERT ON cartao_vacina
FOR EACH ROW
EXECUTE FUNCTION fn_atualizar_prontuario_vacina();

-- 4. Procedure para concluir consulta e atualizar prontuario
CREATE OR REPLACE PROCEDURE sp_concluir_consulta(
    IN p_id_consulta INTEGER,
    IN p_diagnostico TEXT,
    IN p_observacoes TEXT DEFAULT NULL
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_id_animal   INTEGER;
    v_nome_animal VARCHAR(128);
BEGIN
    IF p_diagnostico IS NULL OR char_length(trim(p_diagnostico)) = 0 THEN
        RAISE EXCEPTION 'O diagnostico nao pode ficar vazio.';
    END IF;

    UPDATE consulta
    SET diagnostico   = trim(p_diagnostico),
        observacoes   = COALESCE(NULLIF(trim(p_observacoes), ''), observacoes),
        status        = 'Concluida',
        atualizado_em = CURRENT_TIMESTAMP
    WHERE id_consulta = p_id_consulta
    RETURNING id_animal INTO v_id_animal;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Consulta com ID % nao encontrada.', p_id_consulta;
    END IF;

    UPDATE prontuario
    SET historico_saude = CONCAT_WS(
        ' | ',
        NULLIF(TRIM(historico_saude), ''),
        'Consulta #' || p_id_consulta || ': ' || trim(p_diagnostico)
    )
    WHERE id_animal = v_id_animal;

    IF NOT FOUND THEN
        SELECT nome INTO v_nome_animal
        FROM animal
        WHERE id_animal = v_id_animal;

        INSERT INTO prontuario (nome, historico_saude, id_animal)
        VALUES (
            'Prontuario ' || COALESCE(v_nome_animal, 'Animal #' || v_id_animal),
            'Consulta #' || p_id_consulta || ': ' || trim(p_diagnostico),
            v_id_animal
        );
    END IF;
END;
$$;

-- 5. Perfis e permissoes
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'role_atendente') THEN
        CREATE ROLE role_atendente;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'role_veterinario') THEN
        CREATE ROLE role_veterinario;
    END IF;
END
$$;

GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO role_atendente;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO role_veterinario;

GRANT SELECT ON clinica, veterinario, prontuario, cartao_vacina TO role_atendente;
GRANT SELECT, INSERT, UPDATE ON cliente, animal, consulta       TO role_atendente;
GRANT SELECT ON vw_agendamentos_resumo, vw_prontuario_resumido  TO role_atendente;
REVOKE DELETE ON prontuario FROM role_atendente;

GRANT SELECT ON clinica, cliente, veterinario, animal           TO role_veterinario;
GRANT SELECT, UPDATE ON consulta                                TO role_veterinario;
GRANT SELECT, INSERT, UPDATE ON cartao_vacina, prontuario       TO role_veterinario;
GRANT SELECT ON vw_agendamentos_resumo, vw_prontuario_resumido  TO role_veterinario;
GRANT EXECUTE ON PROCEDURE sp_concluir_consulta(INTEGER, TEXT, TEXT) TO role_veterinario;
