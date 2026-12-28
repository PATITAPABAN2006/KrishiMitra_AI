import api from "./api";

export async function sendChatMessage({
  message,
  language = "od",
  conversationId = null,
  autoSpeak = false,
  statusFlag = "",
}) {
  const res = await api.post("/assistant/chat/", {
    message,
    language,
    conversation_id: conversationId,
    auto_speak: autoSpeak,
    status_flag: statusFlag,
  });
  return res.data;
}

export async function sendVoiceTurn({
  audioBlob,
  language = "od",
  filename = "recording.webm",
  conversationId = null,
  statusFlag = "",
}) {
  const formData = new FormData();
  formData.append("audio", audioBlob, filename);
  formData.append("language", language);
  if (conversationId) formData.append("conversation_id", conversationId);
  if (statusFlag) formData.append("status_flag", statusFlag);

  const res = await api.post("/assistant/voice-turn/", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}

export async function listConversations() {
  const res = await api.get("/assistant/conversations/");
  return res.data;
}

export async function getConversationDetail(conversationId) {
  const res = await api.get(`/assistant/conversations/${conversationId}/`);
  return res.data;
}

export function base64ToAudioUrl(base64, contentType = "audio/wav") {
  if (!base64) return null;
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) {
    bytes[i] = binary.charCodeAt(i);
  }
  const blob = new Blob([bytes], { type: contentType });
  return URL.createObjectURL(blob);
}