// api.js - Cliente HTTP da API VetPalmas (envia o perfil PostgreSQL em X-DB-Role)

import { getRole } from "./state.js";

export class ApiError extends Error {
  constructor(kind, message, status, detail) {
    super(message);
    this.kind = kind;
    this.status = status;
    this.detail = detail;
  }
}

// Gancho preenchido por ui.js para exibir a mensagem de sucesso
export const hooks = { onMessage: null };

// Executar requisicao e devolver apenas o campo data
async function request(metodo, caminho, { query, body } = {}) {
  let url = `/api${caminho}`;
  if (query) {
    const params = new URLSearchParams();
    for (const [chave, valor] of Object.entries(query)) {
      if (valor !== undefined && valor !== null && String(valor).trim() !== "") params.set(chave, valor);
    }
    const texto = params.toString();
    if (texto) url += `?${texto}`;
  }
  const opcoes = { method: metodo, headers: { "X-DB-Role": getRole() } };
  if (body !== undefined) {
    opcoes.headers["Content-Type"] = "application/json";
    opcoes.body = JSON.stringify(body);
  }
  let resposta;
  try {
    resposta = await fetch(url, opcoes);
  } catch {
    throw new ApiError("conexao", "Não foi possível falar com o servidor. Verifique se ele está em execução.", 0);
  }
  let json;
  try {
    json = await resposta.json();
  } catch {
    throw new ApiError("banco", "Resposta inválida do servidor.", resposta.status);
  }
  if (!json.ok) {
    const e = json.error || {};
    throw new ApiError(e.kind || "banco", e.message || "Erro desconhecido.", resposta.status, e.detail);
  }
  if (metodo !== "GET" && json.message && hooks.onMessage) hooks.onMessage(json.message);
  return json.data;
}

export const api = {
  get: (caminho, query) => request("GET", caminho, { query }),
  post: (caminho, body = {}) => request("POST", caminho, { body }),
  put: (caminho, body = {}) => request("PUT", caminho, { body }),
  del: (caminho) => request("DELETE", caminho),
};
