// relatorios.js - Tela 6: Relatorios e Analises SQL (30 relatorios categorizados de operations.py)

import { api } from "../api.js";
import { mountShell } from "../shell.js";
import { badge, button, executar, field, h, lerValores, table, val } from "../ui.js";

const root = await mountShell({ page: "relatorios", title: "Relatórios e Análises SQL" });

const listaCol = h("aside", { class: "report-list" });
const painel = h("section", { class: "report-panel" });
root.append(h("div", { class: "report-layout" }, listaCol, painel));

let catalogo = [];
let selecionado = null;

// Converter definicao de parametro do catalogo para ui.field
function paramField(p) {
  if (p.type === "select") {
    return field({
      name: p.name,
      label: p.label,
      type: "select",
      value: p.default,
      options: p.options.map((o) => ({ value: o, label: o })),
    });
  }
  const mapTipo = { int: "number", float: "number", date: "date", text: "text" };
  return field({
    name: p.name,
    label: p.label,
    type: mapTipo[p.type] || "text",
    step: p.type === "float" ? "0.01" : undefined,
    value: p.default ?? "",
    required: true,
  });
}

// Renderizar lista lateral agrupada por categoria
function desenharLista() {
  listaCol.replaceChildren();
  const categorias = [...new Set(catalogo.map((r) => r.categoria))];
  for (const cat of categorias) {
    listaCol.append(h("div", { class: "report-cat" }, cat));
    for (const rel of catalogo.filter((r) => r.categoria === cat)) {
      listaCol.append(
        h(
          "button",
          {
            type: "button",
            class: `report-item ${selecionado?.id === rel.id ? "active" : ""}`,
            onClick: () => selecionar(rel),
          },
          rel.titulo,
        ),
      );
    }
  }
}

// Selecionar relatorio e executar imediatamente com parametros padrao
async function selecionar(rel) {
  selecionado = rel;
  desenharLista();

  const areaResultado = h("div", {});
  const form = h(
    "form",
    { class: "panel panel-form" },
    rel.params.length
      ? rel.params.map(paramField)
      : h("span", { class: "muted" }, "Nenhum parâmetro obrigatório para este relatório."),
    button("Executar Relatório", { variante: "primary", tipo: "submit" }),
  );

  const rodar = async () => {
    const params = rel.params.length ? lerValores(form) : {};
    const res = await executar(() => api.post(`/relatorios/${rel.id}`, { params }));
    if (!res) return;
    areaResultado.replaceChildren(
      table({
        title: `Resultado — ${rel.titulo} (${res.rows.length} linha(s))`,
        columns: res.columns.map((rotulo, idx) => ({
          label: rotulo,
          render: (linha) => val(linha[idx]),
        })),
        rows: res.rows,
      }),
    );
  };

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    rodar();
  });

  painel.replaceChildren(
    h(
      "div",
      { class: "report-head" },
      h(
        "div",
        {},
        h("h2", {}, rel.titulo),
        h("div", { class: "muted" }, `Categoria: ${rel.categoria}`),
      ),
      badge(rel.badge, "brand"),
    ),
    form,
    areaResultado,
  );

  await rodar();
}

const lista = await executar(() => api.get("/relatorios"));
if (lista && lista.length) {
  catalogo = lista;
  const padrao = catalogo.find((r) => r.id === "olap-rollup") || catalogo[0];
  await selecionar(padrao);
}
