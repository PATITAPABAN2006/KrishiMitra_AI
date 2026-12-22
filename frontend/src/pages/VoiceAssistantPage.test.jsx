import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import VoiceAssistantPage from "./VoiceAssistantPage";
import {
  getVoiceHistory,
  synthesizeSpeech,
  transcribeAudio,
} from "../services/voiceService";

vi.mock("../services/voiceService", () => ({
  getVoiceHistory: vi.fn(),
  synthesizeSpeech: vi.fn(),
  transcribeAudio: vi.fn(),
}));

describe("VoiceAssistantPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.URL.createObjectURL = vi.fn(() => "blob:mock-audio");
    window.URL.revokeObjectURL = vi.fn();
    getVoiceHistory.mockResolvedValue([]);
  });

  it("renders Obsidian Voice Studio, language tabs, and zero-PII notice", async () => {
    render(<VoiceAssistantPage />);

    expect(screen.getByRole("heading", { name: /voice assistant studio/i })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /ଓଡ଼ିଆ/i })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByRole("tab", { name: /हिन्दी/i })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /english/i })).toBeInTheDocument();
    expect(screen.getByText(/zero-pii protection/i)).toBeInTheDocument();

    await waitFor(() => expect(getVoiceHistory).toHaveBeenCalledTimes(1));
  });

  it("synthesizes Odia speech and shows cartesia provider badge", async () => {
    synthesizeSpeech.mockResolvedValue({
      audioUrl: "blob:odia-audio",
      provider: "cartesia",
      language: "od",
      durationMs: 640,
      interactionId: "1",
    });

    render(<VoiceAssistantPage />);
    fireEvent.click(screen.getByRole("button", { name: /generate & play voice/i }));

    expect(await screen.findByText(/cartesia • 640ms/i)).toBeInTheDocument();
    const audioEl = screen.getByLabelText(/generated speech audio player/i);
    expect(audioEl).toHaveAttribute("src", "blob:odia-audio");
  });

  it("displays amber alert when TTS blocks sensitive PII", async () => {
    const err = new Error("Bad Request");
    err.parsedData = {
      detail: "Please do not share IFSC codes here.",
      pii_warning: {
        detected: true,
        types: ["IFSC"],
        message: "Please do not share IFSC codes here.",
      },
    };
    synthesizeSpeech.mockRejectedValue(err);

    render(<VoiceAssistantPage />);
    fireEvent.click(screen.getByRole("tab", { name: /english/i }));
    fireEvent.change(screen.getByLabelText(/text to convert to speech/i), {
      target: { value: "My IFSC is SBIN0001234" },
    });
    fireEvent.click(screen.getByRole("button", { name: /generate & play voice/i }));

    expect(await screen.findByText(/sensitive information blocked/i)).toBeInTheDocument();
    expect(screen.getByText("IFSC")).toBeInTheDocument();
    expect(screen.getByText(/please do not share ifsc codes here/i)).toBeInTheDocument();
  });

  it("transcribes uploaded audio file and renders provider badge + PII warning", async () => {
    transcribeAudio.mockResolvedValue({
      interaction_id: 7,
      transcript: "My Aadhaar is [REDACTED_AADHAAR]",
      language: "en",
      provider: "groq-whisper",
      duration_ms: 510,
      pii_warning: {
        detected: true,
        types: ["AADHAAR"],
        message: "Aadhaar was automatically masked.",
      },
    });

    render(<VoiceAssistantPage />);
    fireEvent.click(screen.getByRole("tab", { name: /english/i }));

    const fileInput = screen.getByLabelText(/upload audio file/i);
    const audioFile = new File(["RIFFfake"], "question.wav", { type: "audio/wav" });
    fireEvent.change(fileInput, { target: { files: [audioFile] } });

    expect(await screen.findByText(/\[REDACTED_AADHAAR\]/i)).toBeInTheDocument();
    expect(screen.getByText(/groq-whisper • 510ms/i)).toBeInTheDocument();
    expect(screen.getByText("AADHAAR")).toBeInTheDocument();
  });
});