-- ddl_schema.sql - Estrutura do banco da rede veterinaria (Palmas - TO)
BEGIN;

-- 1. Limpeza de tabelas, tipos e dominios existentes
DROP TABLE IF EXISTS consulta       CASCADE;
DROP TABLE IF EXISTS cartao_vacina  CASCADE;
DROP TABLE IF EXISTS prontuario     CASCADE;
DROP TABLE IF EXISTS animal         CASCADE;
DROP TABLE IF EXISTS veterinario    CASCADE;
DROP TABLE IF EXISTS cliente        CASCADE;
DROP TABLE IF EXISTS clinica        CASCADE;
DROP TABLE IF EXISTS animais        CASCADE;
DROP TABLE IF EXISTS clientes       CASCADE;
DROP TABLE IF EXISTS clinicas       CASCADE;

DROP TYPE   IF EXISTS status_consulta_enum CASCADE;
DROP DOMAIN IF EXISTS dm_peso_positivo     CASCADE;
DROP DOMAIN IF EXISTS dm_texto_obrigatorio CASCADE;

-- 2. Dominios e tipos
CREATE DOMAIN dm_texto_obrigatorio AS VARCHAR(128)
    CHECK (char_length(trim(VALUE)) > 0);

CREATE DOMAIN dm_peso_positivo AS NUMERIC(5,2)
    CHECK (VALUE > 0);

CREATE TYPE status_consulta_enum AS ENUM ('Agendada', 'Concluida', 'Cancelada');

-- 3. Criacao das tabelas

-- 3.1 clinica
CREATE TABLE clinica (
    id_clinica  SERIAL PRIMARY KEY,
    nome        dm_texto_obrigatorio NOT NULL,
    telefone    VARCHAR(20),
    endereco    TEXT
);

-- 3.2 cliente
CREATE TABLE cliente (
    id_cliente  SERIAL PRIMARY KEY,
    nome        dm_texto_obrigatorio NOT NULL,
    cpf         VARCHAR(14),
    telefone    VARCHAR(20),
    endereco    TEXT,
    id_clinica  INTEGER
);

-- 3.3 veterinario
CREATE TABLE veterinario (
    id_veterinario  SERIAL PRIMARY KEY,
    nome            dm_texto_obrigatorio NOT NULL,
    crmv            VARCHAR(20),
    telefone        VARCHAR(20),
    especialidade   VARCHAR(50),
    id_clinica      INTEGER NOT NULL
        CONSTRAINT fk_veterinario_clinica
        REFERENCES clinica (id_clinica)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
);

-- 3.4 animal
CREATE TABLE animal (
    id_animal           SERIAL PRIMARY KEY,
    nome                dm_texto_obrigatorio NOT NULL,
    especie             VARCHAR(50) NOT NULL
        CONSTRAINT chk_animal_especie CHECK (
            LOWER(TRIM(especie)) IN (
                'cão', 'cao', 'gato', 'ave', 'roedor', 'coelho',
                'réptil', 'reptil', 'outro'
            )
        ),
    raca                VARCHAR(50),
    sexo                VARCHAR(10),
    data_de_nascimento  DATE,
    peso                dm_peso_positivo,
    id_cliente          INTEGER NOT NULL
        CONSTRAINT fk_animal_cliente
        REFERENCES cliente (id_cliente)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

-- 3.5 prontuario
CREATE TABLE prontuario (
    id_prontuario    SERIAL PRIMARY KEY,
    nome             dm_texto_obrigatorio NOT NULL,
    historico_saude  TEXT,
    alergias         TEXT,
    observacoes      TEXT,
    id_animal        INTEGER NOT NULL
        CONSTRAINT fk_prontuario_animal
        REFERENCES animal (id_animal)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

-- 3.6 cartao_vacina
CREATE TABLE cartao_vacina (
    id_vacina       SERIAL PRIMARY KEY,
    nome_vacina     VARCHAR(100) NOT NULL,
    data_aplicacao  DATE NOT NULL,
    numero_da_dose  INTEGER,
    proxima_dose    DATE,
    observacoes     TEXT,
    id_animal       INTEGER NOT NULL
        CONSTRAINT fk_vacina_animal
        REFERENCES animal (id_animal)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    id_veterinario  INTEGER
        CONSTRAINT fk_vacina_veterinario
        REFERENCES veterinario (id_veterinario)
        ON DELETE SET NULL
        ON UPDATE CASCADE
);

-- 3.7 consulta
CREATE TABLE consulta (
    id_consulta          SERIAL PRIMARY KEY,
    data_de_atendimento  DATE NOT NULL,
    horario              TIME WITHOUT TIME ZONE,
    status               status_consulta_enum NOT NULL DEFAULT 'Agendada',
    motivo               TEXT,
    diagnostico          TEXT,
    observacoes          TEXT,
    atualizado_em        TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    id_animal            INTEGER NOT NULL
        CONSTRAINT fk_consulta_animal
        REFERENCES animal (id_animal)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,
    id_veterinario       INTEGER
        CONSTRAINT fk_consulta_veterinario
        REFERENCES veterinario (id_veterinario)
        ON DELETE SET NULL
        ON UPDATE CASCADE,
    id_clinica           INTEGER NOT NULL
        CONSTRAINT fk_consulta_clinica
        REFERENCES clinica (id_clinica)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
);

-- 4. Restricoes via ALTER TABLE

-- 4.1 FK cliente -> clinica
ALTER TABLE cliente
    ADD CONSTRAINT fk_cliente_clinica
    FOREIGN KEY (id_clinica)
    REFERENCES clinica (id_clinica)
    ON DELETE RESTRICT
    ON UPDATE CASCADE;

ALTER TABLE cliente
    ALTER COLUMN id_clinica SET NOT NULL;

-- 4.2 Restricoes CHECK
ALTER TABLE animal
    ADD CONSTRAINT chk_animal_sexo
    CHECK (sexo IN ('M', 'F', 'Macho', 'Fêmea', 'Femea'));

ALTER TABLE animal
    ADD CONSTRAINT chk_animal_peso
    CHECK (peso > 0);

ALTER TABLE animal
    ADD CONSTRAINT chk_animal_nascimento
    CHECK (data_de_nascimento <= CURRENT_DATE);

ALTER TABLE cartao_vacina
    ADD CONSTRAINT chk_vacina_nome
    CHECK (char_length(trim(nome_vacina)) > 0);

ALTER TABLE cartao_vacina
    ADD CONSTRAINT chk_vacina_dose
    CHECK (numero_da_dose > 0);

ALTER TABLE cartao_vacina
    ADD CONSTRAINT chk_vacina_proxima_dose
    CHECK (proxima_dose >= data_aplicacao);

ALTER TABLE clinica
    ADD CONSTRAINT chk_clinica_nome
    CHECK (char_length(trim(nome)) > 0);

-- 4.3 Restricoes UNIQUE
ALTER TABLE cliente
    ADD CONSTRAINT uq_cliente_cpf UNIQUE (cpf);

ALTER TABLE veterinario
    ADD CONSTRAINT uq_veterinario_crmv UNIQUE (crmv);

ALTER TABLE prontuario
    ADD CONSTRAINT uq_prontuario_animal UNIQUE (id_animal);

-- 5. Indices
CREATE INDEX IF NOT EXISTS idx_animal_nome           ON animal (nome);
CREATE INDEX IF NOT EXISTS idx_animal_cliente        ON animal (id_cliente);
CREATE INDEX IF NOT EXISTS idx_animal_especie        ON animal (especie);
CREATE INDEX IF NOT EXISTS idx_cliente_clinica       ON cliente (id_clinica);
CREATE INDEX IF NOT EXISTS idx_veterinario_clinica   ON veterinario (id_clinica);
CREATE INDEX IF NOT EXISTS idx_consulta_data         ON consulta (data_de_atendimento);
CREATE INDEX IF NOT EXISTS idx_consulta_animal       ON consulta (id_animal);
CREATE INDEX IF NOT EXISTS idx_consulta_veterinario  ON consulta (id_veterinario);
CREATE INDEX IF NOT EXISTS idx_consulta_clinica      ON consulta (id_clinica);
CREATE INDEX IF NOT EXISTS idx_vacina_animal         ON cartao_vacina (id_animal);
CREATE INDEX IF NOT EXISTS idx_vacina_veterinario    ON cartao_vacina (id_veterinario);
CREATE INDEX IF NOT EXISTS idx_vacina_proxima_dose   ON cartao_vacina (proxima_dose);

CREATE UNIQUE INDEX IF NOT EXISTS idx_uq_consulta_agenda_vet
    ON consulta (id_veterinario, data_de_atendimento, horario)
    WHERE id_veterinario IS NOT NULL
      AND horario IS NOT NULL
      AND status <> 'Cancelada';

-- 6. Classificacao inicial de vacinas sem observacao
UPDATE cartao_vacina
SET observacoes = CASE
        WHEN proxima_dose IS NULL                              THEN 'Esquema vacinal concluido'
        WHEN proxima_dose <  CURRENT_DATE                      THEN 'Dose atrasada - reagendar'
        WHEN proxima_dose <= CURRENT_DATE + INTERVAL '30 days' THEN 'Dose proxima - avisar tutor'
        ELSE 'Vacinacao em dia'
    END
WHERE observacoes IS NULL;

COMMIT;
