import api from "./api";

export async function transcribeAudio(audioBlob, language = "en", filename = "recording.webm") {
  const formData = new FormData();
  formData.append("audio", audioBlob, filename);
  formData.append("language", language);

  const res = await api.post("/voice/transcribe/", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}

export async function synthesizeSpeech(text, language = "en") {
  try {
    const res = await api.post(
      "/voice/synthesize/",
      { text, language },
      { responseType: "blob" }
    );
    const audioUrl = URL.createObjectURL(res.data);
    return {
      audioUrl,
      provider: res.headers["x-voice-provider"] || "unknown",
      language: res.headers["x-voice-language"] || language,
      durationMs: res.headers["x-voice-duration-ms"]
        ? Number(res.headers["x-voice-duration-ms"])
        : null,
      interactionId: res.headers["x-voice-interaction-id"] || null,
      contentType: res.headers["content-type"] || res.data.type || "audio/wav",
    };
  } catch (err) {
    // When responseType is 'blob', Axios wraps JSON error bodies inside a Blob.
    const data = err?.response?.data;
    if (data instanceof Blob) {
      try {
        const textBody = await data.text();
        const parsed = JSON.parse(textBody);
        err.parsedData = parsed;
      } catch {
        // Leave original error untouched if body is not valid JSON.
      }
    }
    throw err;
  }
}

export async function getVoiceHistory() {
  const res = await api.get("/voice/history/");
  return res.data;
}