-- operacoes_base.sql - Exercicios de DDL e DML em tabela temporaria
BEGIN;

-- 1. Criar tabela temporaria
CREATE TEMP TABLE exemplo_cliente (
    id_cliente INTEGER PRIMARY KEY,
    nome       VARCHAR(128) NOT NULL,
    telefone   VARCHAR(20)
);

-- 2. Alterar tabela (ADD, ALTER, DROP)
ALTER TABLE exemplo_cliente
    ADD COLUMN situacao VARCHAR(10) NOT NULL DEFAULT 'ativo';
ALTER TABLE exemplo_cliente
    ALTER COLUMN telefone TYPE VARCHAR(30);
ALTER TABLE exemplo_cliente
    ADD COLUMN observacao_temp TEXT;
ALTER TABLE exemplo_cliente
    DROP COLUMN observacao_temp;

-- 3. Inserir registros
INSERT INTO exemplo_cliente (id_cliente, nome, telefone)
VALUES (1, 'Ana Exemplo', '(63) 99000-0001'),
       (2, 'Bruno Exemplo', '(63) 99000-0002');

-- 4. Atualizar telefone
UPDATE exemplo_cliente
SET telefone = '(63) 99991-2930'
WHERE id_cliente = 1;

-- 5. Atualizar situacao com CASE WHEN
UPDATE exemplo_cliente
SET situacao = CASE
    WHEN id_cliente = 1 THEN 'revisado'
    ELSE situacao
END
WHERE id_cliente = 1;

-- 6. Copiar registros com INSERT INTO ... SELECT
CREATE TEMP TABLE exemplo_cliente_backup (
    id_cliente INTEGER PRIMARY KEY,
    nome       VARCHAR(128) NOT NULL,
    telefone   VARCHAR(30),
    situacao   VARCHAR(10) NOT NULL
);

INSERT INTO exemplo_cliente_backup (id_cliente, nome, telefone, situacao)
SELECT id_cliente, nome, telefone, situacao
FROM exemplo_cliente
WHERE situacao = 'revisado';

-- 7. Deletar registro e consultar
DELETE FROM exemplo_cliente WHERE id_cliente = 2;

SELECT * FROM exemplo_cliente ORDER BY id_cliente;
SELECT * FROM exemplo_cliente_backup ORDER BY id_cliente;

-- 8. Remover tabelas temporarias
DROP TABLE IF EXISTS exemplo_cliente_backup CASCADE;
DROP TABLE IF EXISTS exemplo_cliente CASCADE;

COMMIT;
