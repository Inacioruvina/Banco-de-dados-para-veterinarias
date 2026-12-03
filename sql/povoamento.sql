-- povoamento.sql - Dados iniciais da rede veterinaria (Palmas - TO)
BEGIN;

-- 1. Clinicas
INSERT INTO clinica (nome, telefone, endereco) VALUES
    ('Clinica Vet Palmas Norte', '(63) 3215-1001', 'Quadra 104 Norte, Av. LO-02, Palmas - TO'),
    ('Clinica Vet Palmas Sul',   '(63) 3215-2002', 'Quadra 604 Sul, Av. Teotonio Segurado, Palmas - TO'),
    ('Clinica Vet Taquaralto',   '(63) 3224-3003', 'Av. Tocantins, Qd. 12, Taquaralto, Palmas - TO');

-- 2. Clientes
INSERT INTO cliente (nome, cpf, telefone, endereco, id_clinica) VALUES
    ('Ana Clara Souza',   '111.111.111-11', '(63) 99101-1001', 'Quadra 106 Norte, Al. 04, Palmas - TO',
        (SELECT id_clinica FROM clinica WHERE nome = 'Clinica Vet Palmas Norte')),
    ('Bruno Mendes',      '222.222.222-22', '(63) 99202-2002', 'Quadra 504 Sul, Al. 12, Palmas - TO',
        (SELECT id_clinica FROM clinica WHERE nome = 'Clinica Vet Palmas Sul')),
    ('Carla Ribeiro',     '333.333.333-33', '(63) 99303-3003', 'Quadra 204 Norte, Al. 07, Palmas - TO',
        (SELECT id_clinica FROM clinica WHERE nome = 'Clinica Vet Palmas Norte'));

-- 3. Veterinarios
INSERT INTO veterinario (nome, crmv, telefone, especialidade, id_clinica) VALUES
    ('Dr. Paulo Henrique',  'CRMV-TO 1001', '(63) 98100-1001', 'Clinica Geral',
        (SELECT id_clinica FROM clinica WHERE nome = 'Clinica Vet Palmas Norte')),
    ('Dra. Marina Costa',   'CRMV-TO 1002', '(63) 98200-2002', 'Felinos',
        (SELECT id_clinica FROM clinica WHERE nome = 'Clinica Vet Palmas Sul')),
    ('Dr. Lucas Ferreira',  'CRMV-TO 1003', '(63) 98300-3003', 'Cirurgia',
        (SELECT id_clinica FROM clinica WHERE nome = 'Clinica Vet Taquaralto'));

-- 4. Animais
INSERT INTO animal (nome, especie, raca, sexo, data_de_nascimento, peso, id_cliente) VALUES
    ('Luna', 'Cão',  'Vira-lata',     'F', DATE '2021-04-12', 12.50,
        (SELECT id_cliente FROM cliente WHERE nome = 'Ana Clara Souza')),
    ('Tico', 'Gato', 'Siames',        'M', DATE '2022-09-03',  4.30,
        (SELECT id_cliente FROM cliente WHERE nome = 'Ana Clara Souza')),
    ('Mel',  'Cão',  'Poodle',        'F', DATE '2020-01-20',  6.80,
        (SELECT id_cliente FROM cliente WHERE nome = 'Bruno Mendes')),
    ('Rex',  'Cao',  'Pastor Alemao', 'M', DATE '2018-03-10', 28.40,
        (SELECT id_cliente FROM cliente WHERE nome = 'Bruno Mendes')),
    ('Thor', 'Cão',  'Labrador',      'M', DATE '2019-06-15', 32.00,
        (SELECT id_cliente FROM cliente WHERE nome = 'Carla Ribeiro'));

-- 5. Prontuarios
INSERT INTO prontuario (nome, historico_saude, alergias, observacoes, id_animal) VALUES
    ('Prontuario Luna', 'Castrada em 2022.',           NULL,               'Animal docil.',
        (SELECT id_animal FROM animal WHERE nome = 'Luna')),
    ('Prontuario Tico', 'Sem intercorrencias.',        'Alergia a frango', NULL,
        (SELECT id_animal FROM animal WHERE nome = 'Tico')),
    ('Prontuario Thor', 'Displasia leve de quadril.',  NULL,               'Acompanhar peso.',
        (SELECT id_animal FROM animal WHERE nome = 'Thor'));

-- 6. Cartao de vacinas
INSERT INTO cartao_vacina (nome_vacina, data_aplicacao, numero_da_dose, proxima_dose,
                           observacoes, id_animal, id_veterinario) VALUES
    ('Anti-Rabica', DATE '2025-03-10', 1, DATE '2026-03-10', NULL,
        (SELECT id_animal FROM animal WHERE nome = 'Luna'),
        (SELECT id_veterinario FROM veterinario WHERE nome = 'Dr. Paulo Henrique')),
    ('V10',         DATE '2025-04-10', 1, DATE '2026-04-10', NULL,
        (SELECT id_animal FROM animal WHERE nome = 'Luna'),
        (SELECT id_veterinario FROM veterinario WHERE nome = 'Dr. Paulo Henrique')),
    ('Anti-Rabica', DATE '2025-05-02', 1, DATE '2026-05-02', NULL,
        (SELECT id_animal FROM animal WHERE nome = 'Thor'),
        (SELECT id_veterinario FROM veterinario WHERE nome = 'Dr. Paulo Henrique')),
    ('V4',          DATE '2025-06-20', 2, NULL,              NULL,
        (SELECT id_animal FROM animal WHERE nome = 'Tico'),
        (SELECT id_veterinario FROM veterinario WHERE nome = 'Dra. Marina Costa'));

-- 7. Consultas
INSERT INTO consulta (data_de_atendimento, horario, status, motivo, diagnostico, observacoes,
                      id_animal, id_veterinario, id_clinica) VALUES
    (DATE '2025-03-10', TIME '09:00', 'Concluida', 'Vacinacao',       'Saudavel',           NULL,
        (SELECT id_animal FROM animal WHERE nome = 'Luna'),
        (SELECT id_veterinario FROM veterinario WHERE nome = 'Dr. Paulo Henrique'),
        (SELECT id_clinica FROM clinica WHERE nome = 'Clinica Vet Palmas Norte')),
    (DATE '2025-04-15', TIME '14:30', 'Concluida', 'Coceira intensa', 'Dermatite alergica', 'Retorno em 15 dias',
        (SELECT id_animal FROM animal WHERE nome = 'Tico'),
        (SELECT id_veterinario FROM veterinario WHERE nome = 'Dra. Marina Costa'),
        (SELECT id_clinica FROM clinica WHERE nome = 'Clinica Vet Palmas Sul')),
    (DATE '2025-05-02', TIME '10:15', 'Concluida', 'Claudicacao',     'Displasia leve',     NULL,
        (SELECT id_animal FROM animal WHERE nome = 'Thor'),
        (SELECT id_veterinario FROM veterinario WHERE nome = 'Dr. Paulo Henrique'),
        (SELECT id_clinica FROM clinica WHERE nome = 'Clinica Vet Palmas Norte')),
    (DATE '2025-07-01', TIME '16:00', 'Concluida', 'Check-up anual',  'Saudavel',           NULL,
        (SELECT id_animal FROM animal WHERE nome = 'Mel'),
        (SELECT id_veterinario FROM veterinario WHERE nome = 'Dra. Marina Costa'),
        (SELECT id_clinica FROM clinica WHERE nome = 'Clinica Vet Palmas Sul')),
    (DATE '2026-12-15', TIME '10:00', 'Agendada',  'Revisao anual',   NULL,                 'Confirmar com tutor',
        (SELECT id_animal FROM animal WHERE nome = 'Luna'),
        (SELECT id_veterinario FROM veterinario WHERE nome = 'Dr. Paulo Henrique'),
        (SELECT id_clinica FROM clinica WHERE nome = 'Clinica Vet Palmas Norte'));

-- 8. Classificacao das vacinas inseridas
UPDATE cartao_vacina
SET observacoes = CASE
        WHEN proxima_dose IS NULL                              THEN 'Esquema vacinal concluido'
        WHEN proxima_dose <  CURRENT_DATE                      THEN 'Dose atrasada - reagendar'
        WHEN proxima_dose <= CURRENT_DATE + INTERVAL '30 days' THEN 'Dose proxima - avisar tutor'
        ELSE 'Vacinacao em dia'
    END
WHERE observacoes IS NULL;

COMMIT;
