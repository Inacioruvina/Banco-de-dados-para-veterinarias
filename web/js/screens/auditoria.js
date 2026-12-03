// auditoria.js - Tela 7: Auditoria do Banco (pg_constraint e pg_trigger + pg_proc)

import { api } from "../api.js";
import { mountShell } from "../shell.js";
import { badge, executar, table } from "../ui.js";

const root = await mountShell({ page: "auditoria", title: "Auditoria do Banco" });

const dados = await executar(() =>
  Promise.all([api.get("/auditoria/constraints"), api.get("/auditoria/triggers")]),
);

if (dados) {
  const [constraints, triggers] = dados;
  root.append(
    table({
      title: "Constraints CHECK Ativas (pg_constraint — listar_constraints_check)",
      columns: [
        { label: "Tabela", key: "tabela" },
        { label: "Nome da Constraint", key: "nome" },
        { label: "Definição SQL", key: "definicao" },
      ],
      rows: constraints,
    }),
    table({
      title: "Triggers Ativos (pg_trigger + pg_proc — listar_triggers_banco)",
      columns: [
        { label: "Tabela", key: "tabela" },
        { label: "Nome do Trigger", render: (r) => badge(r.nome, "success") },
        { label: "Função Executada", render: (r) => `${r.funcao}()` },
      ],
      rows: triggers,
    }),
  );
}
