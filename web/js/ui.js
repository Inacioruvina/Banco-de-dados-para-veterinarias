// ui.js - Componentes de interface (DOM seguro, sem innerHTML com dados)

import { ApiError, hooks } from "./api.js";

// Criar elemento DOM
export function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  for (const [chave, valor] of Object.entries(attrs || {})) {
    if (valor === null || valor === undefined || valor === false) continue;
    if (chave === "class") el.className = valor;
    else if (chave.startsWith("on") && typeof valor === "function") el.addEventListener(chave.slice(2).toLowerCase(), valor);
    else el.setAttribute(chave, valor === true ? "" : valor);
  }
  anexar(el, children);
  return el;
}

function anexar(el, filhos) {
  for (const filho of filhos.flat(Infinity)) {
    if (filho === null || filho === undefined || filho === false) continue;
    el.append(filho instanceof Node ? filho : document.createTextNode(String(filho)));
  }
}

// Data local de hoje (AAAA-MM-DD)
export function hoje() {
  const d = new Date();
  const dois = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${dois(d.getMonth() + 1)}-${dois(d.getDate())}`;
}

// Formatar peso em kg
export function fmtPeso(valor) {
  return valor === null || valor === undefined ? "—" : `${Number(valor).toFixed(2)} kg`;
}

// Valor vazio vira traco
export function val(valor) {
  return valor === null || valor === undefined || valor === "" ? "—" : valor;
}

// ── Toasts ───────────────────────────────────────────────────────────────

let pilha = null;

// Exibir toast (success, info, danger, permission)
export function toast(tipo, mensagem, titulo) {
  if (!pilha) {
    pilha = h("div", { class: "toast-stack" });
    document.body.append(pilha);
  }
  const el = h("div", { class: `toast toast-${tipo}` }, titulo && h("strong", {}, titulo), mensagem);
  el.addEventListener("click", () => el.remove());
  pilha.append(el);
  setTimeout(() => el.remove(), tipo === "success" || tipo === "info" ? 5000 : 8000);
}

// Mostrar erro da API como toast conforme o tipo
export function notificarErro(erro) {
  if (!(erro instanceof ApiError)) {
    toast("danger", erro?.message || "Erro inesperado.");
    return;
  }
  const titulos = {
    permissao: "Permissão negada",
    restricao: "Operação bloqueada",
    unico: "Violação de UNIQUE",
    check: "Violação de regra do banco",
    referencia: "Referência inválida",
    validacao: "Dados inválidos",
    nao_encontrado: "Não encontrado",
    conexao: "Sem conexão",
    banco: "Erro no banco",
  };
  toast(erro.kind === "permissao" ? "permission" : "danger", erro.message, titulos[erro.kind]);
}

// Mensagem de sucesso enviada pela API
hooks.onMessage = (mensagem) => toast(mensagem.includes("SET NULL") ? "info" : "success", mensagem);

// Executar acao assíncrona tratando erro com toast
export async function executar(acao) {
  try {
    return await acao();
  } catch (erro) {
    notificarErro(erro);
    return undefined;
  }
}

// ── Componentes basicos ──────────────────────────────────────────────────

export function badge(texto, tom = "neutral") {
  return h("span", { class: `badge badge-${tom}` }, texto);
}

export function button(rotulo, { variante = "secondary", onClick, pequeno = false, tipo = "button" } = {}) {
  const classes = ["btn", variante !== "secondary" && `btn-${variante}`, pequeno && "btn-sm"].filter(Boolean).join(" ");
  return h("button", { class: classes, type: tipo, onClick }, rotulo);
}

// Badge de status da consulta
export function statusBadge(status) {
  const tons = { Agendada: "warning", Concluida: "success", Cancelada: "danger" };
  return badge(status, tons[status] || "neutral");
}

// Celula do veterinario (badge quando removido)
export function vetCell(nome) {
  return nome === "Veterinario nao atribuido/removido" ? badge(nome, "neutral") : nome;
}

// Preencher opcoes de um select
function preencherOpcoes(select, opcoes, valor, placeholder) {
  select.replaceChildren();
  if (placeholder !== undefined) select.append(h("option", { value: "" }, placeholder));
  for (const o of opcoes) select.append(h("option", { value: o.value }, o.label));
  if (valor !== undefined && valor !== null) select.value = String(valor);
}

// Campo de formulario (text, number, date, time, textarea, select)
export function field(f) {
  const id = `f_${f.name}`;
  let controle;
  if (f.type === "select") {
    controle = h("select", { id, name: f.name, required: f.required });
    preencherOpcoes(controle, f.options || [], f.value, f.placeholder);
  } else if (f.type === "textarea") {
    controle = h("textarea", { id, name: f.name, rows: f.rows || 3, required: f.required, placeholder: f.placeholder });
    controle.value = f.value ?? "";
  } else {
    controle = h("input", {
      id, name: f.name, type: f.type || "text", required: f.required, placeholder: f.placeholder,
      step: f.step, min: f.min, max: f.max, readonly: f.readonly,
    });
    controle.value = f.value ?? "";
  }
  const extras = [];
  if (f.type === "select" && f.searchable) {
    const busca = h("input", { type: "search", class: "field-search", placeholder: "Buscar na lista..." });
    busca.addEventListener("input", () => {
      const termo = busca.value.trim().toLowerCase();
      const atual = controle.value;
      preencherOpcoes(controle, (f.options || []).filter((o) => o.label.toLowerCase().includes(termo)), atual, f.placeholder);
    });
    extras.push(busca);
  }
  return h("div", { class: "field" }, h("label", { for: id }, f.label), ...extras, controle, f.help && h("span", { class: "help" }, f.help));
}

// Ler valores do formulario (texto aparado)
export function lerValores(form) {
  const dados = {};
  for (const [chave, valor] of new FormData(form)) dados[chave] = typeof valor === "string" ? valor.trim() : valor;
  return dados;
}

// Tabela com titulo, colunas e linhas
export function table({ title, columns, rows, empty = "Nenhum registro encontrado." }) {
  const cabecalho = h("tr", {}, columns.map((c) => h("th", {}, c.label)));
  const corpo = rows.map((linha, i) =>
    h("tr", {}, columns.map((c) => h("td", {}, c.render ? c.render(linha, i) : val(linha[c.key])))));
  const conteudo = rows.length
    ? h("div", { class: "table-scroll" }, h("table", {}, h("thead", {}, cabecalho), h("tbody", {}, corpo)))
    : h("div", { class: "empty" }, empty);
  return h("section", { class: "table-card" }, title && h("header", {}, title), conteudo);
}

// Botoes segmentados (abas / filtros)
export function segmented({ items, value, onChange }) {
  const raiz = h("div", { class: "tabs" });
  const desenhar = (atual) => {
    raiz.replaceChildren(...items.map((it) =>
      button(it.label, { variante: it.id === atual ? "primary" : "secondary", onClick: () => { desenhar(it.id); onChange(it.id); } })));
  };
  desenhar(value);
  return raiz;
}

// Modal com formulario; resolve true quando onSubmit conclui com sucesso
export function openModal({
  title, subtitle, fields = [], note, noteTone = "ok",
  submitLabel = "Salvar", submitVariant = "primary", cancelLabel = "Cancelar", onSubmit,
}) {
  return new Promise((resolver) => {
    const botaoCancelar = button(cancelLabel, { onClick: () => fechar(false) });
    const botaoEnviar = button(submitLabel, { variante: submitVariant, tipo: "submit" });
    const form = h("form", { class: "modal-form" },
      fields.map(field),
      note && h("div", { class: `note note-${noteTone}` }, note),
      h("div", { class: "modal-footer" }, botaoCancelar, botaoEnviar));
    const modal = h("div", { class: "modal", role: "dialog", "aria-modal": "true" },
      h("div", {}, h("h2", {}, title), subtitle && h("div", { class: "subtitle" }, subtitle)), form);
    const fundo = h("div", { class: "modal-overlay" }, modal);

    function fechar(resultado) {
      document.removeEventListener("keydown", aoTeclar);
      fundo.remove();
      resolver(resultado);
    }
    function aoTeclar(e) {
      if (e.key === "Escape") fechar(false);
    }
    document.addEventListener("keydown", aoTeclar);
    fundo.addEventListener("mousedown", (e) => { if (e.target === fundo) fechar(false); });

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      botaoEnviar.disabled = true;
      try {
        await onSubmit(lerValores(form));
        fechar(true);
      } catch (erro) {
        notificarErro(erro);
        botaoEnviar.disabled = false;
      }
    });

    document.body.append(fundo);
    const primeiro = form.querySelector("input:not([readonly]):not([type=search]), select, textarea");
    if (primeiro) primeiro.focus();
  });
}
