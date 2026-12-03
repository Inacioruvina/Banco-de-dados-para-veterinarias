// shell.js - Layout fixo: sidebar (unidade, perfil, navegacao) e barra superior

import { api } from "./api.js";
import { badge, h, notificarErro } from "./ui.js";
import { ROLES, getClinica, getRole, setClinica, setRole } from "./state.js";

const NAVEGACAO = [
  { key: "agendamentos", label: "Agendamentos e Consultas", href: "agendamentos.html" },
  { key: "vacinacao", label: "Vacinação e Reforços", href: "vacinacao.html" },
  { key: "prontuarios", label: "Prontuários Clínicos", href: "prontuarios.html" },
  { key: "animais", label: "Animais e Tutores", href: "animais.html" },
  { key: "veterinarios", label: "Veterinários e Clínicas", href: "veterinarios.html" },
  { key: "relatorios", label: "Relatórios e Análises SQL", href: "relatorios.html" },
  { key: "auditoria", label: "Auditoria do Banco", href: "auditoria.html" },
];

// Montar o layout e devolver o elemento de conteudo da tela
export async function mountShell({ page, title }) {
  document.title = `${title} · VetPalmas`;
  const role = getRole();
  const roleAtual = ROLES.find((r) => r.value === role);

  const selUnidade = h("select", { id: "sel-unidade" }, h("option", { value: "" }, "Todas as Unidades"));
  selUnidade.addEventListener("change", () => { setClinica(selUnidade.value); location.reload(); });

  const selPerfil = h("select", { id: "sel-perfil" }, ROLES.map((r) => h("option", { value: r.value }, r.label)));
  selPerfil.value = role;
  selPerfil.addEventListener("change", () => { setRole(selPerfil.value); location.reload(); });

  const badgeUnidade = badge("Unidade: Todas as Unidades", "brand");
  const sidebar = h("aside", { class: "sidebar" },
    h("div", { class: "brand" },
      h("span", { class: "logo-mark" }, "VP"),
      h("div", {}, h("div", { class: "brand-title" }, "VetPalmas"), h("div", { class: "brand-sub" }, "Rede Veterinária · Palmas – TO"))),
    h("div", { class: "field" }, h("label", { for: "sel-unidade" }, "Unidade Ativa (Palmas – TO)"), selUnidade),
    h("div", { class: "field" },
      h("label", { for: "sel-perfil" }, "Perfil PostgreSQL (SET ROLE)"), selPerfil,
      roleAtual.tag && h("span", { class: "role-tag" }, roleAtual.tag)),
    h("nav", { class: "nav" }, h("div", { class: "nav-title" }, "NAVEGAÇÃO"),
      NAVEGACAO.map((n) => h("a", { href: n.href, class: n.key === page ? "active" : "" }, n.label))));

  const content = h("main", { class: "content" });
  const topbar = h("header", { class: "topbar" },
    h("h1", {}, title),
    h("div", { class: "badges" }, badgeUnidade, badge(`Perfil: ${roleAtual.label}`, "neutral")));
  document.getElementById("app").replaceChildren(h("div", { class: "app" }, sidebar, h("div", { class: "main" }, topbar, content)));

  try {
    const clinicas = await api.get("/clinicas");
    for (const c of clinicas) selUnidade.append(h("option", { value: c.id_clinica }, c.nome));
    selUnidade.value = getClinica();
    if (selUnidade.value !== getClinica()) { setClinica(""); selUnidade.value = ""; }
    badgeUnidade.textContent = `Unidade: ${selUnidade.selectedOptions[0].textContent}`;
  } catch (erro) {
    notificarErro(erro);
  }
  return content;
}
