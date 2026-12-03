// agendamentos.js - Tela 1: Agendamentos e Consultas (vw_agendamentos_resumo + CRUD + sp_concluir_consulta)

import { api } from "../api.js";
import { mountShell } from "../shell.js";
import { getClinica, setClinica } from "../state.js";
import { button, executar, h, hoje, openModal, statusBadge, table, val, vetCell } from "../ui.js";

const root = await mountShell({ page: "agendamentos", title: "Agendamentos e Consultas" });

let clinicas = [];
let veterinarios = [];
let animais = [];
let filtroVet = "";

const selClinica = h("select", { id: "flt-clinica" });
const selVet = h("select", { id: "flt-vet" });
const areaTabela = h("div", {});

// Carregar listas auxiliares e agendamentos
async function carregarTudo() {
  await executar(async () => {
    [clinicas, veterinarios, animais] = await Promise.all([
      api.get("/clinicas"),
      api.get("/veterinarios"),
      api.get("/animais"),
    ]);
    selClinica.replaceChildren(
      h("option", { value: "" }, "Todas as Unidades"),
      ...clinicas.map((c) => h("option", { value: c.id_clinica }, c.nome)),
    );
    selClinica.value = getClinica();

    selVet.replaceChildren(
      h("option", { value: "" }, "Todos os Veterinários"),
      ...veterinarios.map((v) => h("option", { value: v.id_veterinario }, `${v.nome} (${v.clinica})`)),
    );
    selVet.value = filtroVet;
  });
  await carregarTabela();
}

// Consultar vw_agendamentos_resumo com filtros rapidos
async function carregarTabela() {
  const linhas = await executar(() =>
    api.get("/agendamentos", { id_clinica: selClinica.value, id_veterinario: selVet.value }),
  );
  if (!linhas) return;
  areaTabela.replaceChildren(
    table({
      title: "Resumo de Agendamentos (vw_agendamentos_resumo)",
      empty: "Nenhum agendamento encontrado para os filtros selecionados.",
      columns: [
        { label: "ID (#)", render: (r) => `#${r.id_consulta}` },
        { label: "Data", key: "data_de_atendimento" },
        { label: "Horário", render: (r) => val(r.horario) },
        { label: "Status", render: (r) => statusBadge(r.status) },
        { label: "Animal", key: "animal" },
        { label: "Veterinário", render: (r) => vetCell(r.veterinario) },
        { label: "Clínica", key: "clinica" },
        { label: "Motivo", key: "motivo" },
        { label: "Diagnóstico", key: "diagnostico" },
        {
          label: "Ações",
          render: (r) =>
            h(
              "div",
              { class: "btn-group" },
              button("Concluir Consulta", {
                variante: r.status === "Agendada" ? "primary" : "secondary",
                pequeno: true,
                onClick: () => abrirModalConcluir(r),
              }),
              button("Cancelar / Remover", {
                variante: "danger",
                pequeno: true,
                onClick: () => abrirModalRemover(r),
              }),
            ),
        },
      ],
      rows: linhas,
    }),
  );
}

// Modal 1A - Novo Agendamento de Consulta
async function abrirModalNovo() {
  const ok = await openModal({
    title: "Novo Agendamento de Consulta",
    subtitle: "INSERT INTO consulta (status = 'Agendada')",
    submitLabel: "Agendar Consulta",
    fields: [
      {
        name: "id_animal",
        label: "Animal (espécie, raça e tutor)",
        type: "select",
        required: true,
        searchable: true,
        placeholder: "Selecione o animal...",
        options: animais.map((a) => ({
          value: a.id_animal,
          label: `${a.nome} (${a.especie} - ${a.raca || "SRD"} | Tutor: ${a.tutor})`,
        })),
      },
      {
        name: "id_veterinario",
        label: "Veterinário (especialidade e clínica vinculada)",
        type: "select",
        required: true,
        searchable: true,
        placeholder: "Selecione o veterinário...",
        options: veterinarios.map((v) => ({
          value: v.id_veterinario,
          label: `${v.nome} (${v.especialidade || "Clínica Geral"} · ${v.clinica})`,
        })),
      },
      { name: "data_de_atendimento", label: "Data do Atendimento (AAAA-MM-DD)", type: "date", required: true, value: hoje() },
      { name: "horario", label: "Horário da Consulta (HH:MM)", type: "time", required: true, value: "09:00" },
      { name: "motivo", label: "Motivo da consulta", type: "text", placeholder: "Ex.: Check-up anual, Vacinação" },
    ],
    onSubmit: (dados) => api.post("/agendamentos", dados),
  });
  if (ok) await carregarTabela();
}

// Modal 1B - Concluir Consulta (CALL sp_concluir_consulta)
async function abrirModalConcluir(registro) {
  const ok = await openModal({
    title: "Concluir Consulta (sp_concluir_consulta)",
    subtitle: `Consulta #${registro.id_consulta} · Animal: ${registro.animal}`,
    submitLabel: "Confirmar Conclusão",
    note: "Ao concluir, o status muda para 'Concluida' e o diagnóstico é anexado automaticamente ao prontuário do animal.",
    fields: [
      { name: "_info", label: "Consulta / Animal", type: "text", readonly: true, value: `#${registro.id_consulta} — ${registro.animal}` },
      { name: "diagnostico", label: "Diagnóstico (obrigatório)", type: "textarea", required: true, value: registro.diagnostico === "Pendente" ? "" : registro.diagnostico },
      { name: "observacoes", label: "Observações (opcional)", type: "textarea", placeholder: "Recomendações de retorno ou cuidados" },
    ],
    onSubmit: (dados) => api.post(`/agendamentos/${registro.id_consulta}/concluir`, dados),
  });
  if (ok) await carregarTabela();
}

// Confirmar exclusao do agendamento (DELETE FROM consulta)
async function abrirModalRemover(registro) {
  const ok = await openModal({
    title: "Cancelar / Remover Agendamento",
    subtitle: `Consulta #${registro.id_consulta} · Animal: ${registro.animal} (${registro.data_de_atendimento})`,
    submitLabel: "Confirmar Remoção",
    submitVariant: "danger",
    note: "Esta ação executa DELETE FROM consulta para o agendamento selecionado.",
    noteTone: "warn",
    onSubmit: () => api.del(`/agendamentos/${registro.id_consulta}`),
  });
  if (ok) await carregarTabela();
}

selClinica.addEventListener("change", () => {
  setClinica(selClinica.value);
  location.reload();
});
selVet.addEventListener("change", () => {
  filtroVet = selVet.value;
  carregarTabela();
});

root.append(
  h(
    "div",
    { class: "toolbar" },
    h(
      "div",
      { class: "toolbar-group" },
      h("div", { class: "field" }, h("label", { for: "flt-clinica" }, "Unidade"), selClinica),
      h("div", { class: "field" }, h("label", { for: "flt-vet" }, "Filtrar por Veterinário (list_by_vet)"), selVet),
    ),
    button("+ Novo Agendamento", { variante: "primary", onClick: abrirModalNovo }),
  ),
  areaTabela,
);

await carregarTudo();
