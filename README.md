# Sistema de Gestão de Clínica Veterinária — VetPalmas (Palmas – TO) 🐾

Sistema de gerenciamento para múltiplas clínicas veterinárias em Palmas – TO (unidades, clientes/tutores, animais, prontuários, vacinas, consultas/agendamentos, relatórios OLAP e auditoria), com banco **PostgreSQL**, backend em **Python (`pyodbc`)** e **interface Web Dark Mode** (além de menus CLI).

---

## Equipe do Projeto

* **Integrante 1:** Infraestrutura, Esquema DDL e Conexão ODBC (`sql/ddl_schema.sql`, `src/connection.py`)
* **Integrante 2:** Módulo Clínico, Consultas SQL e Relatórios (`sql/queries.sql`, `src/operations.py`, `src/reports.py`)
* **Integrante 3:** Automação, Segurança, Conjuntos/Subconsultas/OLAP e Interface (`sql/automation.sql`, `src/main.py`, `src/services.py`, `src/web_server.py`, `web/`)
* **Integrante 4:** Povoamento de Dados, QA e Documentação (`sql/povoamento.sql`, `docs/`, `tests/`)

---

## Tecnologias Utilizadas

* **Banco de Dados:** PostgreSQL (Domínios, ENUM, Constraints `CHECK`/`UNIQUE`, `ON DELETE SET NULL` e `RESTRICT`, Views, Function + Trigger, Stored Procedure, Roles `GRANT`/`REVOKE`, CTEs recursivas, Window Functions e OLAP `ROLLUP`/`CUBE`)
* **Backend:** Python 3.10+ + `pyodbc` (`psqlODBC`) + servidor HTTP nativo (`src/web_server.py`)
* **Frontend Web:** HTML5 + CSS3 Dark Mode (Preto e Verde) + JavaScript ES Modules (`web/`)

---

## Como Executar

Requisitos: Python 3.10+, PostgreSQL e driver ODBC `psqlODBC` (PostgreSQL Unicode).

```powershell
py -m pip install -r requirements.txt
Copy-Item .env.example .env   # preencha DB_PORT, DB_DATABASE, DB_USER e DB_PASSWORD

# 1. Criar e popular o banco PostgreSQL
psql -U postgres -c "CREATE DATABASE veterinaria_db"
psql -U postgres -d veterinaria_db -f sql/ddl_schema.sql
psql -U postgres -d veterinaria_db -f sql/povoamento.sql
psql -U postgres -d veterinaria_db -f sql/automation.sql

# 2. Iniciar a aplicação Web (http://127.0.0.1:8000)
py -m src.web_server

# Alternativa CLI (terminal):
py -m src.main
py -m src.reports

# 3. Executar todos os testes automatizados
py -m unittest tests.test_connection tests.test_integrante3 tests.test_sistema_completo tests.test_web_api -v
```
