# Dicionário de Dados - Sistema Veterinário (Palmas - TO)

Reflete exatamente o schema de [ddl_schema.sql](file:///c:/Users/tgsna/OneDrive/Documentos/GitHub/Banco-de-dados-para-veterinarias/sql/ddl_schema.sql) (PostgreSQL, 7 tabelas no singular).

## Regras de Integridade Referencial
- `consulta.id_veterinario` e `cartao_vacina.id_veterinario`: **`ON DELETE SET NULL ON UPDATE CASCADE`** (excluir um veterinário **não** apaga o histórico clínico de consultas nem de vacinas).
- `consulta.id_clinica`, `consulta.id_animal`, `veterinario.id_clinica`, `cliente.id_clinica`: **`ON DELETE RESTRICT ON UPDATE CASCADE`** (impede perda acidental de histórico clínico ou unidades em uso).
- `animal.id_cliente`, `prontuario.id_animal`, `cartao_vacina.id_animal`: **`ON DELETE CASCADE ON UPDATE CASCADE`**.

## Domínios e Tipos Personalizados
- `dm_texto_obrigatorio`: `VARCHAR(128)` com `CHECK (char_length(trim(VALUE)) > 0)`
- `dm_peso_positivo`: `NUMERIC(5,2)` com `CHECK (VALUE > 0)`
- `status_consulta_enum`: `ENUM ('Agendada', 'Concluida', 'Cancelada')`

---

## 1. Tabela: `clinica`
| Coluna | Tipo | Nulo? | Chave / Restrição | Descrição |
| :--- | :--- | :--- | :--- | :--- |
| `id_clinica` | `SERIAL` | NÃO | **PK** | Identificador da clínica |
| `nome` | `dm_texto_obrigatorio` | NÃO | `CHECK` (não vazio) | Nome da unidade em Palmas - TO |
| `telefone` | `VARCHAR(20)` | SIM | - | Telefone de contato |
| `endereco` | `TEXT` | SIM | - | Endereço completo |

## 2. Tabela: `cliente`
| Coluna | Tipo | Nulo? | Chave / Restrição | Descrição |
| :--- | :--- | :--- | :--- | :--- |
| `id_cliente` | `SERIAL` | NÃO | **PK** | Identificador do cliente/tutor |
| `nome` | `dm_texto_obrigatorio` | NÃO | - | Nome completo |
| `cpf` | `VARCHAR(14)` | SIM | **UNIQUE** (`uq_cliente_cpf`) | CPF (único) |
| `telefone` | `VARCHAR(20)` | SIM | - | Telefone de contato |
| `endereco` | `TEXT` | SIM | - | Endereço |
| `id_clinica` | `INTEGER` | NÃO | **FK** (`ON DELETE RESTRICT`) | Clínica do cliente (`clinica.id_clinica`) |

## 3. Tabela: `veterinario`
| Coluna | Tipo | Nulo? | Chave / Restrição | Descrição |
| :--- | :--- | :--- | :--- | :--- |
| `id_veterinario` | `SERIAL` | NÃO | **PK** | Identificador do veterinário |
| `nome` | `dm_texto_obrigatorio` | NÃO | - | Nome completo |
| `crmv` | `VARCHAR(20)` | SIM | **UNIQUE** (`uq_veterinario_crmv`) | Registro profissional (ex.: `CRMV-TO 1001`) |
| `telefone` | `VARCHAR(20)` | SIM | - | Telefone de contato |
| `especialidade` | `VARCHAR(50)` | SIM | - | Especialidade clínica |
| `id_clinica` | `INTEGER` | NÃO | **FK** (`ON DELETE RESTRICT`) | Clínica onde atua (`clinica.id_clinica`) |

## 4. Tabela: `animal`
| Coluna | Tipo | Nulo? | Chave / Restrição | Descrição |
| :--- | :--- | :--- | :--- | :--- |
| `id_animal` | `SERIAL` | NÃO | **PK** | Identificador do animal |
| `nome` | `dm_texto_obrigatorio` | NÃO | - | Nome do animal |
| `especie` | `VARCHAR(50)` | NÃO | `CHECK` (case-insensitive) | Aceita `'Cão'` e `'Cao'` (com ou sem acento), `'Gato'`, `'Ave'`, `'Roedor'`, `'Coelho'`, `'Réptil'`/`'Reptil'`, `'Outro'` |
| `raca` | `VARCHAR(50)` | SIM | - | Raça |
| `sexo` | `VARCHAR(10)` | SIM | `CHECK` | `'M'`, `'F'`, `'Macho'`, `'Fêmea'`, `'Femea'` |
| `data_de_nascimento` | `DATE` | SIM | `CHECK` (`<= CURRENT_DATE`) | Data de nascimento |
| `peso` | `dm_peso_positivo` | SIM | `CHECK` (`> 0`) | Peso em kg |
| `id_cliente` | `INTEGER` | NÃO | **FK** (`ON DELETE CASCADE`) | Tutor (`cliente.id_cliente`) |

## 5. Tabela: `prontuario`
| Coluna | Tipo | Nulo? | Chave / Restrição | Descrição |
| :--- | :--- | :--- | :--- | :--- |
| `id_prontuario` | `SERIAL` | NÃO | **PK** | Identificador do prontuário |
| `nome` | `dm_texto_obrigatorio` | NÃO | - | Título/identificação do prontuário |
| `historico_saude` | `TEXT` | SIM | - | Histórico clínico (atualizado via trigger e procedure) |
| `alergias` | `TEXT` | SIM | - | Alergias conhecidas |
| `observacoes` | `TEXT` | SIM | - | Observações gerais |
| `id_animal` | `INTEGER` | NÃO | **FK + UNIQUE** (`1:1`) | Animal (`animal.id_animal`, `ON DELETE CASCADE`) |

## 6. Tabela: `cartao_vacina`
| Coluna | Tipo | Nulo? | Chave / Restrição | Descrição |
| :--- | :--- | :--- | :--- | :--- |
| `id_vacina` | `SERIAL` | NÃO | **PK** | Identificador do registro vacinal |
| `nome_vacina` | `VARCHAR(100)` | NÃO | `CHECK` (não vazio) | Nome da vacina |
| `data_aplicacao` | `DATE` | NÃO | - | Data de aplicação |
| `numero_da_dose` | `INTEGER` | SIM | `CHECK` (`> 0`) | Número da dose |
| `proxima_dose` | `DATE` | SIM | `CHECK` (`>= data_aplicacao`) | Data prevista da próxima dose |
| `observacoes` | `TEXT` | SIM | - | Status/observações da vacinação |
| `id_animal` | `INTEGER` | NÃO | **FK** (`ON DELETE CASCADE`) | Animal (`animal.id_animal`) |
| `id_veterinario` | `INTEGER` | **SIM** | **FK** (`ON DELETE SET NULL`) | Veterinário aplicador (`veterinario.id_veterinario`) |

## 7. Tabela: `consulta`
| Coluna | Tipo | Nulo? | Chave / Restrição | Descrição |
| :--- | :--- | :--- | :--- | :--- |
| `id_consulta` | `SERIAL` | NÃO | **PK** | Identificador da consulta |
| `data_de_atendimento` | `DATE` | NÃO | - | Data do atendimento |
| `horario` | `TIME` | SIM | Índice único parcial c/ vet e data | Horário (sem fuso) |
| `status` | `status_consulta_enum` | NÃO | `DEFAULT 'Agendada'` | `'Agendada'`, `'Concluida'` ou `'Cancelada'` |
| `motivo` | `TEXT` | SIM | - | Motivo da consulta |
| `diagnostico` | `TEXT` | SIM | - | Diagnóstico registrado |
| `observacoes` | `TEXT` | SIM | - | Observações clínicas |
| `atualizado_em` | `TIMESTAMP` | NÃO | `DEFAULT CURRENT_TIMESTAMP` | Data/hora da última atualização |
| `id_animal` | `INTEGER` | NÃO | **FK** (`ON DELETE RESTRICT`) | Animal (`animal.id_animal`) |
| `id_veterinario` | `INTEGER` | **SIM** | **FK** (`ON DELETE SET NULL`) | Veterinário responsável (`NULL` se removido) |
| `id_clinica` | `INTEGER` | NÃO | **FK** (`ON DELETE RESTRICT`) | Clínica onde ocorreu (`clinica.id_clinica`) |
