# Plano de Integração Web — VetPalmas (handoff entre agentes)

Objetivo: transformar o projeto (PostgreSQL + Python/pyodbc) em um site que implementa **exatamente** as 7 telas do Figma
([arquivo](https://www.figma.com/design/Dz4wb1KMbI0U5ohFfggsvH)), sem criar nada que não exista no código.

**Como usar este arquivo:** cada PARTE é independente e tem arquivos, contrato e critério de aceite. Um agente novo deve
ler "Regras" + "Contrato da API", pegar a primeira parte com `[ ]` e, ao terminar, marcar `[x]`.

## Regras (valem para todos os agentes)
1. **Somente biblioteca padrão + `pyodbc` + `python-dotenv`.** Nada de Flask/pip novo. Servidor = `http.server`.
2. Todo SQL parametrizado com `?`. Datas/horas com `CAST(? AS DATE)` / `CAST(? AS TIME)`.
3. Front-end em HTML/CSS/JS puro (ES modules). **Nunca** usar `innerHTML` com dados: usar `h()` de `web/js/ui.js`.
4. Comentários curtos e objetivos (só o que a função/bloco faz).
5. Não inventar botões, abas, filtros ou campos fora do Figma/do código. Textos exatos estão nas telas do Figma.
6. Cores/tokens: `web/css/styles.css` (`--bg-app:#090D0B`, `--surface:#111815`, `--elevated:#16201C`, `--border:#1F332B`, `--primary:#10B981`).
7. Regra do banco: excluir veterinário **não** apaga consultas (`ON DELETE SET NULL`); clínica/animal com consulta → `RESTRICT`.
8. Validar sempre com: `py -m unittest tests.test_connection tests.test_integrante3 tests.test_sistema_completo tests.test_web_api -v`.

## Arquitetura
```
Navegador (web/*.html + js/css)  ──HTTP/JSON──►  src/web_server.py  ──►  src/services.py (DML/listagens)
                                                                    └─►  src/operations.py (relatórios DQL)
                                                                    └─►  src/web_reports.py (catálogo da Tela 6)
                                                    └─► src/connection.py (pyodbc) ──► PostgreSQL
```
Executar: `py -m src.web_server` → http://127.0.0.1:8000 (porta via `WEB_PORT` no `.env`).
Uma conexão por requisição; perfil via cabeçalho `X-DB-Role` (`SET ROLE`); `commit()` no sucesso, descarta no erro.

## Contrato da API (prefixo `/api`)
Resposta OK: `{"ok":true,"data":...,"message":"..."}`. Erro: `{"ok":false,"error":{"kind","message","detail"}}`.
`kind` → HTTP: `validacao` 400 · `permissao` 403 · `nao_encontrado` 404 · `restricao` 409 · `unico` 409 · `check` 400 · `referencia` 400 · `banco` 500 · `conexao` 503.
Cabeçalho opcional: `X-DB-Role: admin | role_atendente | role_veterinario` (padrão `admin`).

| Método e rota | Corpo / query | Retorno (`data`) |
|---|---|---|
| GET `/api/health` | — | `{status}` |
| GET `/api/clinicas` | — | `[{id_clinica,nome,telefone,endereco,total_consultas}]` |
| POST `/api/clinicas` | `nome,telefone,endereco` | `{id_clinica}` |
| GET `/api/veterinarios` | `crmv_padrao`, `id_clinica` | `[{id_veterinario,nome,crmv,telefone,especialidade,id_clinica,clinica}]` |
| POST `/api/veterinarios` | `nome,crmv,telefone,especialidade,id_clinica` | `{id_veterinario}` |
| PUT `/api/veterinarios/{id}` | `telefone,especialidade,id_clinica` | `{}` |
| DELETE `/api/veterinarios/{id}` | — | `{}` (preserva consultas/vacinas) |
| GET `/api/clientes` | `q` (nome/CPF), `id_clinica` | `[{id_cliente,nome,cpf,telefone,endereco,id_clinica,clinica}]` |
| POST `/api/clientes` | `nome,cpf,telefone,endereco,id_clinica` | `{id_cliente}` |
| PUT `/api/clientes/{id}` | `telefone,endereco` | `{}` |
| GET `/api/animais` | `nome,prefixo,peso_min,faixa_min,faixa_max,id_animal` | `[{id_animal,nome,especie,raca,sexo,data_de_nascimento,peso,id_cliente,tutor}]` |
| GET `/api/animais/{id}/ficha` | — | `{id_animal,nome,especie,raca,peso,total_consultas,total_vacinas}` |
| POST `/api/animais` | `nome,id_cliente,especie,raca,sexo,data_de_nascimento,peso` | `{id_animal}` (cria prontuário) |
| PUT `/api/animais/{id}` | `peso,raca` | `{}` |
| DELETE `/api/animais/{id}` | — | `{}` (409 se tiver consultas) |
| GET `/api/contatos` | — | `[{nome,telefone,origem}]` (UNION) |
| GET `/api/agendamentos` | `id_clinica,id_veterinario` | `[{id_consulta,data_de_atendimento,horario,status,motivo,diagnostico,animal,veterinario,clinica,id_clinica,id_veterinario}]` |
| POST `/api/agendamentos` | `id_animal,id_veterinario,data_de_atendimento,horario,motivo` | `{id_consulta}` |
| POST `/api/agendamentos/{id}/concluir` | `diagnostico,observacoes` | `{}` (CALL sp_concluir_consulta) |
| DELETE `/api/agendamentos/{id}` | — | `{}` |
| GET `/api/vacinas/carteira` | — | `[{id_animal,animal,vacinas_texto,vacinas_array}]` |
| GET `/api/vacinas/buscar` | `nome` | `[{nome,especie}]` |
| GET `/api/vacinas/reforcos` | `id_animal,qtd` | `[{id_animal,animal,nome_vacina,numero_reforco,data_prevista}]` |
| POST `/api/vacinas` | `id_animal,id_veterinario,nome_vacina,data_aplicacao,numero_da_dose,proxima_dose,observacoes` | `{id_vacina}` (dispara trigger) |
| POST `/api/vacinas/atualizar-status` | `id_animal` | `{atualizados}` |
| GET `/api/prontuarios` | `filtro=todos\|com_alergia\|sem_alergia\|natural_join` | `[{id_prontuario,id_animal,nome,animal,especie,alergias,historico_saude,observacoes}]` |
| PUT `/api/prontuarios/{id_animal}` | `alergias,observacoes` | `{}` |
| GET `/api/relatorios` | — | catálogo `[{id,categoria,titulo,badge,params:[{name,label,type,default,options}],columns:[...]}]` |
| POST `/api/relatorios/{id}` | `{params}` | `{columns:[...],rows:[[...]]}` |
| GET `/api/auditoria/constraints` | — | `[{tabela,nome,definicao}]` |
| GET `/api/auditoria/triggers` | — | `[{tabela,nome,funcao}]` |

## Partes

### PARTE 1 — Camada de serviços  `[x]`
Arquivo: `src/services.py`. Funções sem `input()`: listagens (`listar_*`) e DML (`criar_*`, `atualizar_*`, `remover_*`,
`concluir_consulta`, `registrar_vacina`, `atualizar_status_vacinas`) com validação (`ValueError`, `NotFoundError`).
Aceite: `py -c "import src.services"` sem erro; testes da Parte 6 cobrem o fluxo.

### PARTE 2 — Servidor HTTP + catálogo de relatórios  `[x]`
Arquivos: `src/web_server.py`, `src/web_reports.py`; `sql/automation.sql` (view ganha `id_veterinario`).
Aceite: `py -m src.web_server` sobe; `GET /api/health` = ok; todas as rotas do contrato respondem; erros PostgreSQL viram `kind` acima.

### PARTE 3 — Front-end base  `[x]`
Arquivos: `web/index.html`, `web/css/styles.css`, `web/js/state.js`, `web/js/api.js`, `web/js/ui.js`, `web/js/shell.js`.
Convenções: `h(tag, attrs, ...filhos)` cria DOM; `api.get/post/put/del` devolvem `data` e disparam toast com `message`; `openModal({...})` devolve `Promise<boolean>`;
`table({title, columns:[{label,key,render}], rows})`; `mountShell({page,title})` devolve o elemento de conteúdo (use `await`).
Entrega: sidebar 260px (unidade ativa, perfil PostgreSQL, 7 itens), topbar com 2 badges, tabela, modal, toasts (4 estados), abas.
Aceite: `shell.js` monta layout; trocar unidade/perfil recarrega a página e grava em `localStorage`.

### PARTE 4 — Telas 1 a 3  `[x]`
Arquivos: `web/agendamentos.html`, `vacinacao.html`, `prontuarios.html` + `web/js/screens/{agendamentos,vacinacao,prontuarios}.js`.
Inclui Modais 1A, 1B, 2A, 2B, 3A e a confirmação de cancelamento.

### PARTE 5 — Telas 4 a 7  `[x]`
Arquivos: `animais.html`, `veterinarios.html`, `relatorios.html`, `auditoria.html` + `web/js/screens/*.js`.
Inclui Modais 4A–4D, 5A–5C, confirmação SET NULL, Tela 6 (formulário gerado pelo catálogo) e Tela 7.

### PARTE 6 — Testes, README e QA final  `[x]`
Arquivos: `tests/test_web_api.py`, `README.md`.
Aceite: suíte completa verde; servidor sobe e todas as páginas retornam 200; fluxo criar→concluir→remover não deixa resíduos.

## Mapa Figma → arquivo
| Tela Figma | HTML | JS |
|---|---|---|
| 1 Agendamentos e Consultas | `agendamentos.html` | `screens/agendamentos.js` |
| 2 Vacinação e Reforços | `vacinacao.html` | `screens/vacinacao.js` |
| 3 Prontuários Clínicos | `prontuarios.html` | `screens/prontuarios.js` |
| 4 Animais e Tutores | `animais.html` | `screens/animais.js` |
| 5 Veterinários e Clínicas | `veterinarios.html` | `screens/veterinarios.js` |
| 6 Relatórios e Análises SQL | `relatorios.html` | `screens/relatorios.js` |
| 7 Auditoria do Banco | `auditoria.html` | `screens/auditoria.js` |
