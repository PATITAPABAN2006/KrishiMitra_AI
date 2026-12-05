import api, { TOKEN_KEYS } from "./api";

export function saveTokens(tokens) {
  localStorage.setItem(TOKEN_KEYS.ACCESS, tokens.access);
  localStorage.setItem(TOKEN_KEYS.REFRESH, tokens.refresh);
}

export function clearTokens() {
  localStorage.removeItem(TOKEN_KEYS.ACCESS);
  localStorage.removeItem(TOKEN_KEYS.REFRESH);
}

export async function registerFarmer(payload) {
  const res = await api.post("/auth/register/", payload);
  return res.data;
}

export async function loginUser(payload) {
  const res = await api.post("/auth/login/", payload);
  return res.data;
}

export async function fetchCurrentUser() {
  const res = await api.get("/auth/me/");
  return res.data;
}