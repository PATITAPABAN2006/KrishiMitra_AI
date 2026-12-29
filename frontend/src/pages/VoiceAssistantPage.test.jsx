import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import VoiceAssistantPage from "./VoiceAssistantPage";
import {
  listConversations,
  sendChatMessage,
  sendVoiceTurn,
} from "../services/assistantService";

vi.mock("../services/assistantService", async (importOriginal) => {
  const actual = await importOriginal();
  return {
    ...actual,
    listConversations: vi.fn(),
    getConversationDetail: vi.fn(),
    sendChatMessage: vi.fn(),
    sendVoiceTurn: vi.fn(),
  };
});

describe("VoiceAssistantPage (Unified Auto-Speaking AI Assistant)", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.URL.createObjectURL = vi.fn(() => "blob:auto-reply");
    window.URL.revokeObjectURL = vi.fn();
    listConversations.mockResolvedValue([]);
  });

  it("renders assistant, language tabs, quick actions, and Zero-PII notice", async () => {
    render(<VoiceAssistantPage />);
    expect(screen.getByRole("heading", { name: /krishimitra ai assistant/i })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /ଓଡ଼ିଆ/i })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByText(/zero-pii guard/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /check my combined benefits/i })).toBeInTheDocument();
    await waitFor(() => expect(listConversations).toHaveBeenCalledTimes(1));
  });

  it("runs hands-free voice turn and renders transcript + auto-reply + replay button", async () => {
    sendVoiceTurn.mockResolvedValue({
      conversation_id: "conv-1",
      channel: "VOICE",
      transcript: "ମୋ ଟଙ୍କା କାହିଁକି ବନ୍ଦ ହେଲା?",
      stt_provider: "groq-whisper",
      reply_text: "ଆପଣଙ୍କ NPCI DBT ଲିଙ୍କ୍ ସକ୍ରିୟ କରନ୍ତୁ।",
      llm_provider: "gemini",
      tts_provider: "cartesia",
      audio_base64: btoa("RIFFmock"),
      audio_content_type: "audio/wav",
      pii_warning: { detected: false, types: [], message: null },
      sources: [],
      benefit_breakdown: [],
      additional_eligible_supports: [],
    });

    render(<VoiceAssistantPage />);
    const fileInput = screen.getByLabelText(/upload audio question/i);
    const file = new File(["RIFFfake"], "q.wav", { type: "audio/wav" });
    fireEvent.change(fileInput, { target: { files: [file] } });

    expect(await screen.findByText(/ମୋ ଟଙ୍କା କାହିଁକି ବନ୍ଦ ହେଲା/i)).toBeInTheDocument();
    expect(screen.getByText(/ଆପଣଙ୍କ NPCI DBT/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /replay voice/i })).toBeInTheDocument();
  });

  it("renders Benefit Maximizer card when checking combined benefits", async () => {
    sendChatMessage.mockResolvedValue({
      conversation_id: "conv-2",
      channel: "TEXT",
      reply_text: "You may qualify for ₹10,000/year in annual cash benefits.",
      llm_provider: "gemini",
      total_annual_benefit_inr: 10000,
      potential_additional_inr: 0,
      benefit_breakdown: [
        {
          scheme_slug: "pm-kisan",
          scheme_name: "PM-KISAN",
          status: "PRELIMINARY_ELIGIBLE",
          annual_amount_inr: 6000,
        },
        {
          scheme_slug: "odisha-cm-kisan",
          scheme_name: "Odisha CM-KISAN",
          status: "PRELIMINARY_ELIGIBLE",
          annual_amount_inr: 4000,
        },
      ],
      additional_eligible_supports: [{ scheme_name: "PMFBY" }],
      pii_warning: { detected: false, types: [], message: null },
      sources: [],
    });

    render(<VoiceAssistantPage />);
    fireEvent.click(screen.getByRole("button", { name: /check my combined benefits/i }));

    expect(await screen.findByText(/₹10,000\/yr/i)).toBeInTheDocument();
    expect(screen.getByText(/PM-KISAN/i)).toBeInTheDocument();
    expect(screen.getByText(/Odisha CM-KISAN/i)).toBeInTheDocument();
  });

  it("opens money-stoppage flags and renders Fix-It Action Card", async () => {
    sendChatMessage.mockResolvedValue({
      conversation_id: "conv-3",
      channel: "TEXT",
      reply_text: "Visit your bank branch to enable NPCI DBT seeding.",
      llm_provider: "gemini",
      troubleshooting_card: {
        flag: "NPCI_DBT_INACTIVE",
        title: "NPCI DBT Mapper Inactive",
        reason: "Your bank account is not mapped with NPCI DBT.",
        reason_od: "ବ୍ୟାଙ୍କ ଖାତାରେ NPCI DBT ମ୍ୟାପିଂ ସକ୍ରିୟ ନାହିଁ।",
        where_to_visit: "Your Bank Branch",
        documents_to_carry: ["Bank Passbook (carry physically)"],
        official_source_url: "https://pmkisan.gov.in",
      },
      pii_warning: { detected: false, types: [], message: null },
      sources: [],
      benefit_breakdown: [],
      additional_eligible_supports: [],
    });

    render(<VoiceAssistantPage />);
    fireEvent.click(screen.getByRole("button", { name: /why did my money stop/i }));
    fireEvent.click(screen.getByRole("button", { name: /npci dbt mapper inactive/i }));

    expect(await screen.findByText(/fix-it action card/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/fix-it action card/i)).toHaveTextContent(/your bank branch/i);
  });
});