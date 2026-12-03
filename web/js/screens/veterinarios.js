// veterinarios.js - Tela 5: Veterinarios e Clinicas (CRUD + filtro CRMV '_' + ON DELETE SET NULL)

import { api } from "../api.js";
import { mountShell } from "../shell.js";
import { getClinica } from "../state.js";
import { badge, button, executar, field, h, lerValores, openModal, table, val } from "../ui.js";

const root = await mountShell({ page: "veterinarios", title: "Veterinários e Clínicas" });

let clinicas = [];
let padraoCrmv = "";

const areaCards = h("div", { class: "cards" });
const areaTabela = h("div", {});

const formCrmv = h(
  "form",
  { class: "panel panel-form" },
  field({
    name: "crmv_padrao",
    label: "Filtrar por padrão CRMV com coringa '_' (buscar_veterinarios_padrao_crmv)",
    placeholder: "Ex.: CRMV-TO ____",
    value: "",
  }),
  h(
    "div",
    { class: "btn-group" },
    button("Aplicar Filtro CRMV", { variante: "primary", tipo: "submit" }),
    button("Limpar", {
      onClick: () => {
        formCrmv.reset();
        padraoCrmv = "";
        carregarVeterinarios();
      },
    }),
  ),
);

formCrmv.addEventListener("submit", (e) => {
  e.preventDefault();
  padraoCrmv = lerValores(formCrmv).crmv_padrao;
  carregarVeterinarios();
});

// Carregar cards das clinicas de Palmas - TO
async function carregarClinicas() {
  const lista = await executar(() => api.get("/clinicas"));
  if (!lista) return;
  clinicas = lista;
  areaCards.replaceChildren(
    ...clinicas.map((c) =>
      h(
        "div",
        { class: "unit-card" },
        h(
          "div",
          { class: "row" },
          h("span", {}, `#${c.id_clinica} · ${c.nome}`),
          badge(`${c.total_consultas} consulta(s)`, "brand"),
        ),
        h("div", {}, `Tel: ${val(c.telefone)}`),
        h("div", { class: "muted" }, val(c.endereco)),
      ),
    ),
  );
}

// Carregar tabela de veterinarios
async function carregarVeterinarios() {
  const linhas = await executar(() =>
    api.get("/veterinarios", { crmv_padrao: padraoCrmv, id_clinica: getClinica() }),
  );
  if (!linhas) return;
  areaTabela.replaceChildren(
    table({
      title: "Veterinários Cadastrados",
      columns: [
        { label: "ID", render: (r) => `#${r.id_veterinario}` },
        { label: "Nome", key: "nome" },
        { label: "CRMV", render: (r) => val(r.crmv) },
        { label: "Telefone", render: (r) => val(r.telefone) },
        { label: "Especialidade", render: (r) => val(r.especialidade) },
        { label: "Clínica", key: "clinica" },
        {
          label: "Ações",
          render: (r) =>
            h(
              "div",
              { class: "btn-group" },
              button("Editar", { pequeno: true, onClick: () => abrirModalEditarVet(r) }),
              button("Remover", { variante: "danger", pequeno: true, onClick: () => abrirModalRemoverVet(r) }),
            ),
        },
      ],
      rows: linhas,
    }),
  );
}

// Modal 5A - Cadastrar Veterinario
async function abrirModalNovoVet() {
  const ok = await openModal({
    title: "Cadastrar Veterinário",
    subtitle: "INSERT INTO veterinario",
    submitLabel: "Cadastrar Veterinário",
    fields: [
      { name: "nome", label: "Nome completo (obrigatório)", required: true, placeholder: "Ex.: Dra. Fernanda Lima" },
      { name: "crmv", label: "CRMV (único, ex.: CRMV-TO 1234)", placeholder: "CRMV-TO 1004" },
      { name: "telefone", label: "Telefone", placeholder: "(63) 98100-0000" },
      { name: "especialidade", label: "Especialidade", placeholder: "Clínica Geral" },
      {
        name: "id_clinica",
        label: "Clínica vinculada (obrigatório)",
        type: "select",
        required: true,
        value: getClinica() || (clinicas[0]?.id_clinica ?? ""),
        options: clinicas.map((c) => ({ value: c.id_clinica, label: c.nome })),
      },
    ],
    onSubmit: (dados) => api.post("/veterinarios", dados),
  });
  if (ok) await carregarVeterinarios();
}

// Modal 5B - Cadastrar Nova Clinica
async function abrirModalNovaClinica() {
  const ok = await openModal({
    title: "Cadastrar Nova Clínica",
    subtitle: "INSERT INTO clinica (Palmas – TO)",
    submitLabel: "Cadastrar Clínica",
    fields: [
      { name: "nome", label: "Nome da Clínica (obrigatório)", required: true, placeholder: "Ex.: Clinica Vet Palmas Centro" },
      { name: "telefone", label: "Telefone", placeholder: "(63) 3215-0000" },
      { name: "endereco", label: "Endereço (Palmas – TO)", placeholder: "Quadra 103 Sul, Av. JK, Palmas - TO" },
    ],
    onSubmit: (dados) => api.post("/clinicas", dados),
  });
  if (ok) location.reload();
}

// Modal 5C - Editar Dados do Veterinario
async function abrirModalEditarVet(registro) {
  const ok = await openModal({
    title: "Editar Dados do Veterinário",
    subtitle: `${registro.nome} (ID #${registro.id_veterinario})`,
    submitLabel: "Salvar Alterações",
    fields: [
      { name: "telefone", label: "Telefone", value: registro.telefone || "" },
      { name: "especialidade", label: "Especialidade", value: registro.especialidade || "" },
      {
        name: "id_clinica",
        label: "Clínica (transferência de unidade)",
        type: "select",
        required: true,
        value: registro.id_clinica,
        options: clinicas.map((c) => ({ value: c.id_clinica, label: c.nome })),
      },
    ],
    onSubmit: (dados) => api.put(`/veterinarios/${registro.id_veterinario}`, dados),
  });
  if (ok) await carregarVeterinarios();
}

// Modal de confirmacao - Remover Veterinario (ON DELETE SET NULL)
async function abrirModalRemoverVet(registro) {
  const ok = await openModal({
    title: "Remover Veterinário",
    subtitle: `${registro.nome} (${registro.crmv || "Sem CRMV"})`,
    submitLabel: "Confirmar Remoção",
    submitVariant: "danger",
    note:
      "Integridade Referencial (ON DELETE SET NULL): remover este veterinário NÃO apagará nenhuma consulta nem vacina já registrada. " +
      "Os registros históricos permanecerão intactos exibindo 'Veterinario nao atribuido/removido'.",
    noteTone: "warn",
    onSubmit: () => api.del(`/veterinarios/${registro.id_veterinario}`),
  });
  if (ok) await carregarVeterinarios();
}

root.append(
  h(
    "div",
    { class: "toolbar" },
    h("h2", {}, "Unidades em Palmas – TO e Equipe Veterinária"),
    h(
      "div",
      { class: "btn-group" },
      button("+ Cadastrar Nova Clínica", { onClick: abrirModalNovaClinica }),
      button("+ Cadastrar Veterinário", { variante: "primary", onClick: abrirModalNovoVet }),
    ),
  ),
  areaCards,
  formCrmv,
  areaTabela,
);

await carregarClinicas();
await carregarVeterinarios();
