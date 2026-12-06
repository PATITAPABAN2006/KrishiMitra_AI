import api from "./api";

export async function getSchemes(params = {}) {
  const res = await api.get("/schemes/", { params });
  return res.data;
}

export async function getSchemeDetail(slug) {
  const res = await api.get(`/schemes/${slug}/`);
  return res.data;
}