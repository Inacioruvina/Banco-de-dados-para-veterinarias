```mermaid
erDiagram
    clinica {
        int id_clinica PK
        varchar nome
        varchar telefone
        text endereco
    }

    cliente {
        int id_cliente PK
        varchar nome
        varchar cpf UK
        varchar telefone
        text endereco
        int id_clinica FK
    }

    veterinario {
        int id_veterinario PK
        varchar nome
        varchar crmv UK
        varchar telefone
        varchar especialidade
        int id_clinica FK
    }

    animal {
        int id_animal PK
        varchar nome
        varchar especie
        varchar raca
        varchar sexo
        date data_de_nascimento
        numeric peso
        int id_cliente FK
    }

    prontuario {
        int id_prontuario PK
        varchar nome
        text historico_saude
        text alergias
        text observacoes
        int id_animal FK,UK
    }

    cartao_vacina {
        int id_vacina PK
        varchar nome_vacina
        date data_aplicacao
        int numero_da_dose
        date proxima_dose
        text observacoes
        int id_animal FK
        int id_veterinario FK "nullable (SET NULL)"
    }

    consulta {
        int id_consulta PK
        date data_de_atendimento
        time horario
        status_consulta_enum status
        text motivo
        text diagnostico
        text observacoes
        timestamp atualizado_em
        int id_animal FK "RESTRICT"
        int id_veterinario FK "nullable (SET NULL)"
        int id_clinica FK "RESTRICT"
    }

    clinica ||--o{ cliente : "atende (RESTRICT)"
    clinica ||--o{ veterinario : "emprega (RESTRICT)"
    clinica ||--o{ consulta : "sedia (RESTRICT)"
    cliente ||--o{ animal : "possui (CASCADE)"
    animal ||--|| prontuario : "tem 1:1 (CASCADE)"
    animal ||--o{ cartao_vacina : "recebe vacina (CASCADE)"
    animal ||--o{ consulta : "e atendido em (RESTRICT)"
    veterinario |o--o{ cartao_vacina : "aplica (SET NULL)"
    veterinario |o--o{ consulta : "realiza (SET NULL)"
```
