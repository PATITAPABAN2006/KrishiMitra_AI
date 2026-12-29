import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ApplicationsPage from "./ApplicationsPage";
import {
  createApplicationDraft,
  generateQuickFillToken,
  listApplicationDrafts,
  listApplicationTemplates,
  updateApplicationDraft,
} from "../services/applicationService";

vi.mock("../services/applicationService", () => ({
  listApplicationTemplates: vi.fn(),
  listApplicationDrafts: vi.fn(),
  createApplicationDraft: vi.fn(),
  updateApplicationDraft: vi.fn(),
  deleteApplicationDraft: vi.fn(),
  downloadDraftPdf: vi.fn(),
  generateQuickFillToken: vi.fn(),
  revokeQuickFillToken: vi.fn(),
}));

const MOCK_TEMPLATE = {
  id: 1,
  scheme_slug: "pm-kisan",
  title: "PM-KISAN Ready-to-Apply Prep Sheet",
  summary: "Organize non-PII details before applying.",
  official_portal_url: "https://pmkisan.gov.in",
  estimated_minutes: 5,
  steps: [
    {
      step_number: 1,
      title: "Farmer & Location Details",
      title_od: "ଚାଷୀ ଏବଂ ଠିକଣା ତଥ୍ୟ",
      title_hi: "किसान और पता विवरण",
      instruction: "Enter your name as on RoR.",
      field_schema: [
        { key: "full_name", label: "Full Name", type: "text", required: true },
      ],
      documents_to_carry: [],
    },
  ],
};

describe("ApplicationsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    listApplicationTemplates.mockResolvedValue([MOCK_TEMPLATE]);
    listApplicationDrafts.mockResolvedValue([]);
  });

  it("starts a guided draft and generates a 24h Quick-Fill link", async () => {
    const draft = {
      id: "draft-1",
      scheme_slug: "pm-kisan",
      status: "DRAFT",
      current_step: 1,
      answers: { full_name: "Ramesh Sahoo" },
      checklist_state: {},
      completion_percent: 100,
      disclaimer_acknowledged: false,
      has_active_quick_fill: false,
      template_detail: MOCK_TEMPLATE,
    };
    createApplicationDraft.mockResolvedValue(draft);
    updateApplicationDraft.mockResolvedValue(draft);
    generateQuickFillToken.mockResolvedValue({
      token: "tok-123",
      quick_fill_path: "/quick-fill/tok-123",
      expires_at: "2026-12-30T00:00:00Z",
    });

    render(
      <MemoryRouter>
        <ApplicationsPage />
      </MemoryRouter>
    );

    expect(await screen.findByText(/PM-KISAN Ready-to-Apply Prep Sheet/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /start prep sheet/i }));

    expect(await screen.findByDisplayValue("Ramesh Sahoo")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /save step/i }));
    await waitFor(() => expect(updateApplicationDraft).toHaveBeenCalledTimes(1));

    fireEvent.click(screen.getByRole("button", { name: /generate 24h quick-fill link/i }));
    expect(await screen.findByText(/active quick-fill link ready/i)).toBeInTheDocument();
  });

  it("shows Zero-PII error message when backend blocks sensitive input", async () => {
    const draft = {
      id: "draft-2",
      scheme_slug: "pm-kisan",
      status: "DRAFT",
      current_step: 1,
      answers: { full_name: "" },
      checklist_state: {},
      completion_percent: 0,
      disclaimer_acknowledged: false,
      has_active_quick_fill: false,
      template_detail: MOCK_TEMPLATE,
    };
    createApplicationDraft.mockResolvedValue(draft);
    updateApplicationDraft.mockRejectedValue({
      response: { data: { detail: "Do not enter Aadhaar or bank details here." } },
    });

    render(
      <MemoryRouter>
        <ApplicationsPage />
      </MemoryRouter>
    );

    fireEvent.click(await screen.findByRole("button", { name: /start prep sheet/i }));
    fireEvent.click(await screen.findByRole("button", { name: /save step/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/do not enter aadhaar/i);
  });
});