// prontuarios.js - Tela 3: Prontuarios Clinicos (vw_prontuario_resumido, IS [NOT] NULL, NATURAL JOIN e UPDATE)

import { api } from "../api.js";
import { mountShell } from "../shell.js";
import { badge, button, executar, h, openModal, segmented, table, val } from "../ui.js";

const root = await mountShell({ page: "prontuarios", title: "Prontuários Clínicos" });

let filtroAtual = "todos";
const areaTabela = h("div", {});

// Carregar prontuarios conforme filtro segmentado
async function carregar() {
  const linhas = await executar(() => api.get("/prontuarios", { filtro: filtroAtual }));
  if (!linhas) return;
  areaTabela.replaceChildren(
    table({
      title:
        filtroAtual === "natural_join"
          ? "Prontuários Clínicos — Visualização NATURAL JOIN (animal ⋈ prontuario)"
          : "Prontuários Clínicos (vw_prontuario_resumido)",
      columns: [
        { label: "ID Prontuário", render: (r) => (r.id_prontuario ? `#${r.id_prontuario}` : "—") },
        { label: "ID Animal", key: "id_animal" },
        { label: "Título", render: (r) => val(r.nome) },
        { label: "Animal", key: "animal" },
        { label: "Espécie", key: "especie" },
        {
          label: "Alergias",
          render: (r) =>
            r.alergias && !r.alergias.startsWith("Nenhuma") && !r.alergias.startsWith("Sem ")
              ? badge(r.alergias, "warning")
              : val(r.alergias),
        },
        { label: "Histórico de Saúde", key: "historico_saude" },
        { label: "Observações", render: (r) => val(r.observacoes) },
        {
          label: "Ação",
          render: (r) =>
            button("Editar Prontuário", {
              pequeno: true,
              onClick: () => abrirModalEditar(r),
            }),
        },
      ],
      rows: linhas,
    }),
  );
}

// Modal 3A - Editar Prontuario Clinico
async function abrirModalEditar(registro) {
  const semAlergia =
    !registro.alergias ||
    registro.alergias.startsWith("Nenhuma") ||
    registro.alergias.startsWith("Sem ");
  const ok = await openModal({
    title: "Editar Prontuário Clínico",
    subtitle: `Animal selecionado: ${registro.animal} (${registro.especie})`,
    submitLabel: "Salvar Prontuário",
    fields: [
      { name: "_animal", label: "Animal", readonly: true, value: `${registro.animal} (ID #${registro.id_animal})` },
      {
        name: "alergias",
        label: "Alergias conhecidas (deixe vazio para limpar)",
        value: semAlergia ? "" : registro.alergias,
        placeholder: "Ex.: Alergia a frango",
      },
      {
        name: "observacoes",
        label: "Observações clínicas (opcional)",
        type: "textarea",
        value: registro.observacoes && !registro.observacoes.startsWith("Sem ") ? registro.observacoes : "",
      },
    ],
    onSubmit: (dados) => api.put(`/prontuarios/${registro.id_animal}`, dados),
  });
  if (ok) await carregar();
}

root.append(
  segmented({
    value: filtroAtual,
    items: [
      { id: "todos", label: "Todos os Prontuários (View)" },
      { id: "com_alergia", label: "Com Alergia (IS NOT NULL)" },
      { id: "sem_alergia", label: "Sem Alergia (IS NULL)" },
      { id: "natural_join", label: "Visualização NATURAL JOIN" },
    ],
    onChange: (id) => {
      filtroAtual = id;
      carregar();
    },
  }),
  areaTabela,
);

await carregar();
