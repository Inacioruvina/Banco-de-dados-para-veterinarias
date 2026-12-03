// state.js - Contexto da sessao (unidade ativa e perfil PostgreSQL) em localStorage

const CHAVE_CLINICA = "vp_clinica";
const CHAVE_ROLE = "vp_role";

export const ROLES = [
  { value: "admin", label: "Administrador (Padrão)", tag: "" },
  { value: "role_atendente", label: "role_atendente", tag: "Sem DELETE em prontuário" },
  { value: "role_veterinario", label: "role_veterinario", tag: "Acesso clínico e Procedure" },
];

// Unidade ativa (string vazia = todas)
export function getClinica() {
  return localStorage.getItem(CHAVE_CLINICA) || "";
}

export function setClinica(valor) {
  if (valor) localStorage.setItem(CHAVE_CLINICA, valor);
  else localStorage.removeItem(CHAVE_CLINICA);
}

// Perfil PostgreSQL ativo
export function getRole() {
  const salvo = localStorage.getItem(CHAVE_ROLE);
  return ROLES.some((r) => r.value === salvo) ? salvo : "admin";
}

export function setRole(valor) {
  localStorage.setItem(CHAVE_ROLE, valor);
}
