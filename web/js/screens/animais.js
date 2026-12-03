// animais.js - Tela 4: Animais e Tutores (CRUD animal/cliente, buscas reais, fetchone e UNION)

import { api } from "../api.js";
import { mountShell } from "../shell.js";
import { getClinica } from "../state.js";
import { badge, button, executar, field, fmtPeso, h, lerValores, openModal, segmented, table, val } from "../ui.js";

const root = await mountShell({ page: "animais", title: "Animais e Tutores" });

let clinicas = [];
let clientes = [];
let abaAtiva = "animais";
let filtrosAnimais = {};
let filtroTutor = "";

const areaConteudo = h("div", {});

// Carregar clinicas e clientes para selects
async function carregarBase() {
  await executar(async () => {
    [clinicas, clientes] = await Promise.all([
      api.get("/clinicas"),
      api.get("/clientes", { id_clinica: getClinica() }),
    ]);
  });
}

// Renderizar a sub-aba ativa
async function renderizarAba() {
  if (abaAtiva === "animais") {
    const resultado = h("div", {});
    const form = h(
      "form",
      { class: "panel panel-form" },
      field({ name: "nome", label: "Parte do Nome (ILIKE)", placeholder: "Ex.: lu", value: filtrosAnimais.nome || "" }),
      field({ name: "prefixo", label: "Prefixo Exato (LIKE '%')", placeholder: "Ex.: L", value: filtrosAnimais.prefixo || "" }),
      field({ name: "peso_min", label: "Peso Mínimo (> kg)", type: "number", step: "0.01", min: 0, value: filtrosAnimais.peso_min || "" }),
      field({ name: "faixa_min", label: "Faixa Mín. (BETWEEN)", type: "number", step: "0.01", min: 0, value: filtrosAnimais.faixa_min || "" }),
      field({ name: "faixa_max", label: "Faixa Máx. (BETWEEN)", type: "number", step: "0.01", min: 0, value: filtrosAnimais.faixa_max || "" }),
      field({ name: "id_animal", label: "ID Individual", type: "number", min: 1, value: filtrosAnimais.id_animal || "" }),
      h(
        "div",
        { class: "btn-group" },
        button("Filtrar", { variante: "primary", tipo: "submit" }),
        button("Limpar", {
          onClick: () => {
            filtrosAnimais = {};
            renderizarAba();
          },
        }),
      ),
    );
    const buscar = async () => {
      filtrosAnimais = lerValores(form);
      const linhas = await executar(() => api.get("/animais", filtrosAnimais));
      if (!linhas) return;
      resultado.replaceChildren(
        table({
          title: "Animais (Pets) — Ação Remover respeita ON DELETE RESTRICT se houver consultas",
          columns: [
            { label: "ID", render: (r) => `#${r.id_animal}` },
            { label: "Nome", key: "nome" },
            { label: "Espécie", key: "especie" },
            { label: "Raça", render: (r) => val(r.raca) },
            { label: "Sexo", render: (r) => val(r.sexo) },
            { label: "Data de Nascimento", render: (r) => val(r.data_de_nascimento) },
            { label: "Peso (kg)", render: (r) => fmtPeso(r.peso) },
            { label: "Tutor", key: "tutor" },
            {
              label: "Ações",
              render: (r) =>
                h(
                  "div",
                  { class: "btn-group" },
                  button("Editar", { pequeno: true, onClick: () => abrirModalEditarAnimal(r) }),
                  button("Ver Ficha", { pequeno: true, onClick: () => abrirModalFicha(r.id_animal) }),
                  button("Remover", { variante: "danger", pequeno: true, onClick: () => abrirModalRemoverAnimal(r) }),
                ),
            },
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

  if (abaAtiva === "tutores") {
    const resultado = h("div", {});
    const form = h(
      "form",
      { class: "panel panel-form" },
      field({ name: "q", label: "Buscar por Nome ou CPF (ILIKE)", placeholder: "Nome ou CPF...", value: filtroTutor }),
      button("Buscar", { variante: "primary", tipo: "submit" }),
    );
    const buscar = async () => {
      filtroTutor = lerValores(form).q;
      const linhas = await executar(() => api.get("/clientes", { q: filtroTutor, id_clinica: getClinica() }));
      if (!linhas) return;
      resultado.replaceChildren(
        table({
          title: "Tutores (Clientes)",
          columns: [
            { label: "ID", render: (r) => `#${r.id_cliente}` },
            { label: "Nome", key: "nome" },
            { label: "CPF", render: (r) => val(r.cpf) },
            { label: "Telefone", render: (r) => val(r.telefone) },
            { label: "Endereço", render: (r) => val(r.endereco) },
            { label: "Clínica", key: "clinica" },
            { label: "Ação", render: (r) => button("Editar", { pequeno: true, onClick: () => abrirModalEditarTutor(r) }) },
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

  const contatos = await executar(() => api.get("/contatos"));
  if (!contatos) return;
  areaConteudo.replaceChildren(
    table({
      title: "Agenda Unificada de Contatos (UNION)",
      columns: [
        { label: "Nome", key: "nome" },
        { label: "Telefone", render: (r) => val(r.telefone) },
        { label: "Origem", render: (r) => badge(r.origem, r.origem === "Cliente" ? "brand" : "success") },
      ],
      rows: contatos,
    }),
  );
}

// Ficha resumida individual por ID (fetchone)
async function abrirModalFicha(idAnimal) {
  const f = await executar(() => api.get(`/animais/${idAnimal}/ficha`));
  if (!f) return;
  await openModal({
    title: `Ficha Individual — ${f.nome} (fetchone)`,
    subtitle: `operations.buscar_resumo_animal_por_id · ID #${f.id_animal}`,
    submitLabel: "Fechar",
    fields: [
      { name: "_e", label: "Espécie / Raça", readonly: true, value: `${f.especie} — ${f.raca}` },
      { name: "_p", label: "Peso", readonly: true, value: fmtPeso(f.peso) },
      { name: "_c", label: "Total de Consultas / Total de Vacinas", readonly: true, value: `${f.total_consultas} consulta(s) · ${f.total_vacinas} vacina(s)` },
    ],
    onSubmit: async () => {},
  });
}

// Modal 4A - Cadastrar Novo Animal
async function abrirModalNovoAnimal() {
  const todosClientes = await executar(() => api.get("/clientes"));
  if (!todosClientes) return;
  const ok = await openModal({
    title: "Cadastrar Novo Animal (Pet)",
    subtitle: "INSERT INTO animal + prontuário inicial",
    submitLabel: "Cadastrar Animal",
    note: "Um prontuário inicial é criado automaticamente junto com o cadastro.",
    fields: [
      { name: "nome", label: "Nome do Pet (obrigatório)", required: true },
      {
        name: "id_cliente",
        label: "Tutor / Cliente (obrigatório)",
        type: "select",
        required: true,
        searchable: true,
        placeholder: "Selecione o tutor...",
        options: todosClientes.map((c) => ({ value: c.id_cliente, label: `${c.nome} (${c.cpf || "Sem CPF"} · ${c.clinica})` })),
      },
      {
        name: "especie",
        label: "Espécie",
        required: true,
        value: "Cão",
        help: "Aceita 'Cão' ou 'Cao', Gato, Ave, Roedor, Coelho, Réptil/Reptil, Outro",
      },
      { name: "raca", label: "Raça (padrão SRD)", placeholder: "SRD" },
      {
        name: "sexo",
        label: "Sexo",
        type: "select",
        required: true,
        value: "F",
        options: [
          { value: "F", label: "F — Fêmea" },
          { value: "M", label: "M — Macho" },
        ],
      },
      { name: "data_de_nascimento", label: "Data de Nascimento (opcional, <= hoje)", type: "date" },
      { name: "peso", label: "Peso em kg (> 0)", type: "number", step: "0.01", min: 0.01, required: true, value: "8.50" },
    ],
    onSubmit: (dados) => api.post("/animais", dados),
  });
  if (ok) await renderizarAba();
}

// Modal 4B - Cadastrar Novo Tutor
async function abrirModalNovoTutor() {
  const ok = await openModal({
    title: "Cadastrar Novo Tutor (Cliente)",
    subtitle: "INSERT INTO cliente",
    submitLabel: "Cadastrar Tutor",
    fields: [
      { name: "nome", label: "Nome completo (obrigatório)", required: true },
      { name: "cpf", label: "CPF (único)", placeholder: "000.000.000-00" },
      { name: "telefone", label: "Telefone", placeholder: "(63) 99999-0000" },
      { name: "endereco", label: "Endereço em Palmas – TO", placeholder: "Quadra, Alameda, Palmas - TO" },
      {
        name: "id_clinica",
        label: "Clínica vinculada (obrigatório)",
        type: "select",
        required: true,
        value: getClinica() || (clinicas[0]?.id_clinica ?? ""),
        options: clinicas.map((c) => ({ value: c.id_clinica, label: c.nome })),
      },
    ],
    onSubmit: (dados) => api.post("/clientes", dados),
  });
  if (ok) {
    await carregarBase();
    await renderizarAba();
  }
}

// Modal 4C - Editar Dados do Animal
async function abrirModalEditarAnimal(registro) {
  const ok = await openModal({
    title: "Editar Dados do Animal",
    subtitle: `${registro.nome} (ID #${registro.id_animal})`,
    submitLabel: "Salvar Alterações",
    fields: [
      { name: "peso", label: "Peso (kg)", type: "number", step: "0.01", min: 0.01, required: true, value: registro.peso },
      { name: "raca", label: "Raça", value: registro.raca || "" },
    ],
    onSubmit: (dados) => api.put(`/animais/${registro.id_animal}`, dados),
  });
  if (ok) await renderizarAba();
}

// Modal 4D - Editar Dados do Tutor
async function abrirModalEditarTutor(registro) {
  const ok = await openModal({
    title: "Editar Dados do Tutor",
    subtitle: `${registro.nome} (ID #${registro.id_cliente})`,
    submitLabel: "Salvar Alterações",
    fields: [
      { name: "telefone", label: "Telefone", value: registro.telefone || "" },
      { name: "endereco", label: "Endereço", value: registro.endereco || "" },
    ],
    onSubmit: (dados) => api.put(`/clientes/${registro.id_cliente}`, dados),
  });
  if (ok) await renderizarAba();
}

// Confirmar remocao do animal (ON DELETE RESTRICT se houver consultas)
async function abrirModalRemoverAnimal(registro) {
  const ok = await openModal({
    title: "Remover Animal",
    subtitle: `${registro.nome} (ID #${registro.id_animal})`,
    submitLabel: "Confirmar Remoção",
    submitVariant: "danger",
    note: "Integridade Referencial (ON DELETE RESTRICT): o PostgreSQL bloqueará a exclusão caso este animal já possua consultas registradas.",
    noteTone: "warn",
    onSubmit: () => api.del(`/animais/${registro.id_animal}`),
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
        { id: "animais", label: "Animais (Pets)" },
        { id: "tutores", label: "Tutores (Clientes)" },
        { id: "contatos", label: "Agenda Unificada de Contatos (UNION)" },
      ],
      onChange: (id) => {
        abaAtiva = id;
        renderizarAba();
      },
    }),
    h(
      "div",
      { class: "btn-group" },
      button("+ Cadastrar Tutor (Cliente)", { onClick: abrirModalNovoTutor }),
      button("+ Cadastrar Animal (Pet)", { variante: "primary", onClick: abrirModalNovoAnimal }),
    ),
  ),
  areaConteudo,
);

await carregarBase();
await renderizarAba();
