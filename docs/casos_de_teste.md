# Relatório de Casos de Teste e Garantia de Qualidade (QA)

Este documento registra as validações de integridade, restrições (`CHECK`, `PK`, `FK`, `UNIQUE`), automações (`TRIGGER`, `PROCEDURE`, `VIEW`) e regras de negócio executadas no banco de dados PostgreSQL (`veterinaria_db`).

---

## CT-01: Inserção de Animal com Espécie Inválida e Aceitação de `'Cão'` / `'Cao'`
* **Objetivo:** Garantir que a constraint `chk_animal_especie` rejeite espécies inválidas (ex.: `'Papagaio'`) e aceite `'Cão'` com e sem acento (`'Cão'`, `'Cao'`, `'cão'`, `'cao'`).
* **Comando SQL Executado:**
```sql
-- Deve falhar (CHECK violation):
INSERT INTO animal (nome, especie, raca, sexo, data_de_nascimento, peso, id_cliente)
VALUES ('Piu', 'Papagaio', 'Arara', 'M', DATE '2023-01-01', 0.80, 1);

-- Ambos devem ser aceitos:
INSERT INTO animal (nome, especie, raca, sexo, data_de_nascimento, peso, id_cliente)
VALUES ('Bidu', 'Cão', 'SRD', 'M', DATE '2022-05-10', 9.50, 1),
       ('Bob',  'Cao', 'SRD', 'M', DATE '2022-05-10', 9.50, 1);
```
* **Resultado Esperado:** Erro `check_violation` para `'Papagaio'`; sucesso para `'Cão'` e `'Cao'`.

---

## CT-02: Cadastro de Animal associado a Cliente Inexistente (FK)
* **Objetivo:** Verificar que `fk_animal_cliente` bloqueia inserção com `id_cliente` inexistente.
* **Comando SQL Executado:**
```sql
INSERT INTO animal (nome, especie, raca, sexo, data_de_nascimento, peso, id_cliente)
VALUES ('Rex Teste', 'Cão', 'Labrador', 'M', DATE '2022-05-10', 22.00, 9999);
```
* **Resultado Esperado:** Erro `foreign_key_violation`.

---

## CT-03: Preservação do Histórico de Consultas ao Excluir Veterinário (`ON DELETE SET NULL`)
* **Objetivo:** Garantir que excluir um veterinário **não** apaga as consultas já realizadas por ele nem os registros de `cartao_vacina`.
* **Comando SQL Executado:**
```sql
DELETE FROM veterinario WHERE id_veterinario = 1;
SELECT id_consulta, id_veterinario FROM consulta;
SELECT id_consulta, veterinario FROM vw_agendamentos_resumo;
```
* **Resultado Esperado:** As consultas permanecem intactas com `id_veterinario IS NULL`, e `vw_agendamentos_resumo` exibe `'Veterinario nao atribuido/removido'`.

---

## CT-04: Proteção Contra Exclusão de Clínica ou Animal com Histórico (`ON DELETE RESTRICT`)
* **Objetivo:** Impedir a remoção acidental de uma clínica com clientes/consultas ou de um animal que já possui consultas registradas.
* **Comando SQL Executado:**
```sql
DELETE FROM clinica WHERE id_clinica = 1;
DELETE FROM animal  WHERE id_animal  = 1;
```
* **Resultado Esperado:** Erro `foreign_key_violation` (`RESTRICT`) bloqueando a exclusão.

---

## CT-05: Validação de Peso Negativo / Zero (`dm_peso_positivo` + `chk_animal_peso`)
* **Objetivo:** Impedir o cadastro de animal com peso `<= 0`.
* **Comando SQL Executado:**
```sql
INSERT INTO animal (nome, especie, peso, id_cliente)
VALUES ('Bolinha', 'Gato', -3.50, 1);
```
* **Resultado Esperado:** Erro `check_violation`.

---

## CT-06: Automação via Procedure (`sp_concluir_consulta`) e Trigger (`trg_atualiza_prontuario_vacina`)
* **Objetivo:** Verificar que `CALL sp_concluir_consulta(...)` atualiza `status = 'Concluida'`, grava o diagnóstico e anexa o texto em `prontuario.historico_saude`, e que `INSERT INTO cartao_vacina` dispara o trigger anexando a vacina ao prontuário.
* **Comando SQL Executado:**
```sql
CALL sp_concluir_consulta(5, 'Animal saudavel na revisao anual', 'Retorno em 12 meses');
INSERT INTO cartao_vacina (nome_vacina, data_aplicacao, numero_da_dose, id_animal, id_veterinario)
VALUES ('Gripe Canina', CURRENT_DATE, 1, 1, 1);
```
* **Resultado Esperado:** Consulta #5 marcada como `'Concluida'` e `prontuario.historico_saude` contendo ambos os registros anexados via `CONCAT_WS`.
