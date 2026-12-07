import api from "./api";

export async function getEligibilityQuestions(slug) {
  const res = await api.get(`/eligibility/schemes/${slug}/questions/`);
  return res.data;
}

export async function checkSchemeEligibility(schemeSlug, answers) {
  const res = await api.post("/eligibility/check/", {
    scheme_slug: schemeSlug,
    answers,
  });
  return res.data;
}

export async function getEligibilityHistory(schemeSlug) {
  const params = schemeSlug ? { scheme: schemeSlug } : {};
  const res = await api.get("/eligibility/history/", { params });
  return res.data;
}