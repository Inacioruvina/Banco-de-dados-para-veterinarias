// vacinacao.js - Tela 2: Vacinacao e Reforcos (STRING_AGG, Subconsulta IN, WITH RECURSIVE, Trigger e CASE WHEN)

import { api } from "../api.js";
import { mountShell } from "../shell.js";
import { button, executar, field, h, hoje, lerValores, openModal, segmented, table } from "../ui.js";

const root = await mountShell({ page: "vacinacao", title: "Vacinação e Reforços" });

let animais = [];
let veterinarios = [];
let abaAtiva = "carteira";
const areaConteudo = h("div", {});

// Carregar listas para os modais
async function carregarListas() {
  await executar(async () => {
    [animais, veterinarios] = await Promise.all([api.get("/animais"), api.get("/veterinarios")]);
  });
}

// Renderizar a sub-aba ativa
async function renderizarAba() {
  if (abaAtiva === "carteira") {
    const dados = await executar(() => api.get("/vacinas/carteira"));
    if (!dados) return;
    areaConteudo.replaceChildren(
      table({
        title: "Carteira Vacinal Consolidada (STRING_AGG / ARRAY_AGG)",
        columns: [
          { label: "ID Animal", key: "id_animal" },
          { label: "Animal", key: "animal" },
          { label: "Vacinas Aplicadas (texto consolidado)", key: "vacinas_texto" },
          { label: "Vetor de Vacinas (Array)", key: "vacinas_array" },
        ],
        rows: dados,
      }),
    );
    return;
  }

  if (abaAtiva === "buscar") {
    const resultado = h("div", {});
    const form = h(
      "form",
      { class: "panel panel-form" },
      field({ name: "nome", label: "Nome da Vacina (ex.: Anti-Rabica, V10, V4)", value: "Anti-Rabica", required: true }),
      button("Buscar", { variante: "primary", tipo: "submit" }),
    );
    const buscar = async () => {
      const { nome } = lerValores(form);
      const linhas = await executar(() => api.get("/vacinas/buscar", { nome }));
      if (!linhas) return;
      resultado.replaceChildren(
        table({
          title: `Animais vacinados com "${nome}" (Subconsulta IN)`,
          columns: [
            { label: "Nome do Animal", key: "nome" },
            { label: "Espécie", key: "especie" },
          ],
          rows: linhas,
        }),
      );
    };
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      buscar();
    });
    areaConteudo.replaceChildren(form, resultado);
    await buscar();
    return;
  }

  const resultado = h("div", {});
  const form = h(
    "form",
    { class: "panel panel-form" },
    field({ name: "id_animal", label: "ID do Animal (opcional — vazio = todos)", type: "number", min: 1, placeholder: "Todos" }),
    field({ name: "qtd", label: "Quantidade de Reforços (>= 1)", type: "number", min: 1, value: 3, required: true }),
    button("Projetar Reforços", { variante: "primary", tipo: "submit" }),
  );
  const projetar = async () => {
    const { id_animal, qtd } = lerValores(form);
    const linhas = await executar(() => api.get("/vacinas/reforcos", { id_animal, qtd }));
    if (!linhas) return;
    resultado.replaceChildren(
      table({
        title: "Calendário de Reforços Anuais (WITH RECURSIVE)",
        columns: [
          { label: "ID Animal", key: "id_animal" },
          { label: "Animal", key: "animal" },
          { label: "Vacina", key: "nome_vacina" },
          { label: "Nº do Reforço", render: (r) => `#${r.numero_reforco}` },
          { label: "Data Prevista", key: "data_prevista" },
        ],
        rows: linhas,
      }),
    );
  };
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    projetar();
  });
  areaConteudo.replaceChildren(form, resultado);
  await projetar();
}

// Modal 2A - Registrar Aplicacao de Vacina
async function abrirModalVacina() {
  const ok = await openModal({
    title: "Registrar Aplicação de Vacina",
    subtitle: "INSERT INTO cartao_vacina",
    submitLabel: "Registrar Vacina",
    note: "Dispara automaticamente o trigger trg_atualiza_prontuario_vacina no prontuário.",
    fields: [
      {
        name: "id_animal",
        label: "Animal",
        type: "select",
        required: true,
        searchable: true,
        placeholder: "Selecione o animal...",
        options: animais.map((a) => ({ value: a.id_animal, label: `${a.nome} (${a.especie} · Tutor: ${a.tutor})` })),
      },
      {
        name: "id_veterinario",
        label: "Veterinário aplicador",
        type: "select",
        required: true,
        searchable: true,
        placeholder: "Selecione o veterinário...",
        options: veterinarios.map((v) => ({ value: v.id_veterinario, label: `${v.nome} (${v.clinica})` })),
      },
      { name: "nome_vacina", label: "Nome da Vacina (obrigatório)", required: true, placeholder: "Ex.: Anti-Rabica, V10, V4" },
      { name: "data_aplicacao", label: "Data de Aplicação (AAAA-MM-DD)", type: "date", required: true, value: hoje() },
      { name: "numero_da_dose", label: "Número da Dose (1 a 20)", type: "number", min: 1, max: 20, required: true, value: 1 },
      { name: "proxima_dose", label: "Data da Próxima Dose (opcional, >= data de aplicação)", type: "date" },
      { name: "observacoes", label: "Observações (opcional)", placeholder: "Lote ou reação observada" },
    ],
    onSubmit: (dados) => api.post("/vacinas", dados),
  });
  if (ok) await renderizarAba();
}

// Modal 2B - Atualizar Status das Vacinas (UPDATE CASE WHEN)
async function abrirModalStatus() {
  const ok = await openModal({
    title: "Atualizar Status das Vacinas (UPDATE CASE WHEN)",
    subtitle:
      "Sem próxima dose → 'Esquema vacinal concluido' · < hoje → 'Dose atrasada - reagendar' · <= hoje + 30 dias → 'Dose proxima - avisar tutor' · demais → 'Vacinacao em dia'.",
    submitLabel: "Atualizar Status",
    fields: [
      {
        name: "id_animal",
        label: "Animal",
        type: "select",
        required: true,
        searchable: true,
        placeholder: "Selecione o animal...",
        options: animais.map((a) => ({ value: a.id_animal, label: `${a.nome} (ID #${a.id_animal} · ${a.especie})` })),
      },
    ],
    onSubmit: (dados) => api.post("/vacinas/atualizar-status", dados),
  });
  if (ok) await renderizarAba();
}

root.append(
  h(
    "div",
    { class: "toolbar" },
    segmented({
      value: abaAtiva,
      items: [
        { id: "carteira", label: "Carteira Vacinal Consolidada" },
        { id: "buscar", label: "Buscar Animais por Vacina" },
        { id: "reforcos", label: "Calendário de Reforços Anuais (WITH RECURSIVE)" },
      ],
      onChange: (id) => {
        abaAtiva = id;
        renderizarAba();
      },
    }),
    h(
      "div",
      { class: "btn-group" },
      button("Atualizar Status das Vacinas por Animal (CASE WHEN)", { onClick: abrirModalStatus }),
      button("+ Registrar Aplicação de Vacina", { variante: "primary", onClick: abrirModalVacina }),
    ),
  ),
  areaConteudo,
);

await carregarListas();
await renderizarAba();
