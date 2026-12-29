import api from "./api";

export async function listApplicationTemplates() {
  const res = await api.get("/applications/templates/");
  return res.data;
}

export async function listApplicationDrafts() {
  const res = await api.get("/applications/drafts/");
  return res.data;
}

export async function createApplicationDraft(schemeSlug) {
  const res = await api.post("/applications/drafts/", { scheme_slug: schemeSlug });
  return res.data;
}

export async function updateApplicationDraft(draftId, payload) {
  const res = await api.patch(`/applications/drafts/${draftId}/`, payload);
  return res.data;
}

export async function deleteApplicationDraft(draftId) {
  await api.delete(`/applications/drafts/${draftId}/`);
}

export async function generateQuickFillToken(draftId) {
  const res = await api.post(`/applications/drafts/${draftId}/quick-fill-token/`);
  return res.data;
}

export async function revokeQuickFillToken(draftId) {
  const res = await api.delete(`/applications/drafts/${draftId}/quick-fill-token/`);
  return res.data;
}

export async function fetchPublicQuickFill(rawToken) {
  const res = await api.get(`/applications/quick-fill/${rawToken}/`);
  return res.data;
}

export async function downloadDraftPdf(draftId, schemeSlug = "scheme") {
  try {
    const res = await api.get(`/applications/drafts/${draftId}/pdf/`, {
      responseType: "blob",
    });
    const url = URL.createObjectURL(res.data);
    const link = document.createElement("a");
    link.href = url;
    link.download = `krishimitra-${schemeSlug}-prep-sheet.pdf`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    return { expiresAt: res.headers?.["x-quick-fill-expires-at"] || null };
  } catch (err) {
    if (err?.response?.data instanceof Blob) {
      const text = await err.response.data.text();
      let detail = "Could not export PDF.";
      try {
        const parsed = JSON.parse(text);
        if (parsed?.detail) detail = parsed.detail;
      } catch {
        // Response blob wasn't JSON; keep fallback message.
      }
      throw new Error(detail, { cause: err });
    }
    throw err;
  }
}
export async function auditRorDocument(imageFile, expectedName = "") {
  const formData = new FormData();
  formData.append("document", imageFile);
  if (expectedName.trim()) {
    formData.append("expected_name", expectedName.trim());
  }
  const res = await api.post("/applications/audit-ror/", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}