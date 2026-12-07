import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import EligibilityCheckPage from "./EligibilityCheckPage";
import * as eligibilityService from "../services/eligibilityService";

vi.mock("../services/eligibilityService", () => ({
  getEligibilityQuestions: vi.fn(),
  checkSchemeEligibility: vi.fn(),
  getEligibilityHistory: vi.fn(),
}));

const MOCK_QUESTIONS_RESPONSE = {
  scheme_slug: "odisha-cm-kisan",
  scheme_name: "Odisha CM-KISAN Yojana",
  rule_version: 1,
  questions: [
    {
      field_name: "state",
      title: "Odisha Resident",
      question_prompt: "Which state do you reside in?",
      input_type: "TEXT",
      rule_category: "MANDATORY",
      choices: [],
      current_value: "Odisha",
      from_profile: true,
    },
    {
      field_name: "has_agristack_and_ekyc",
      title: "AgriStack Farmer ID & e-KYC",
      question_prompt: "Do you have an AgriStack Farmer ID and Aadhaar e-KYC?",
      input_type: "BOOLEAN",
      rule_category: "VERIFICATION",
      choices: [],
      current_value: null,
      from_profile: false,
    },
  ],
};

function renderEligibilityPage() {
  return render(
    <MemoryRouter initialEntries={["/schemes/odisha-cm-kisan/eligibility"]}>
      <Routes>
        <Route
          path="/schemes/:slug/eligibility"
          element={<EligibilityCheckPage />}
        />
      </Routes>
    </MemoryRouter>
  );
}

describe("EligibilityCheckPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    eligibilityService.getEligibilityQuestions.mockResolvedValue(
      MOCK_QUESTIONS_RESPONSE
    );
    eligibilityService.getEligibilityHistory.mockResolvedValue([]);
  });

  it("submits pre-filled profile + boolean answer and renders Preliminary Eligible", async () => {
    eligibilityService.checkSchemeEligibility.mockResolvedValue({
      id: 1,
      scheme_slug: "odisha-cm-kisan",
      outcome: "PRELIMINARY_ELIGIBLE",
      rule_version_used: 1,
      official_source_url: "https://cmkisan.odisha.gov.in",
      explanation_summary: "Preliminary Eligible: all checked criteria matched.",
      disclaimer: "Preliminary guidance only, not official approval.",
      matched_criteria: [
        {
          rule_code: "cmkisan_odisha_resident",
          title: "Odisha Resident",
          message: "Applicant is a resident of Odisha.",
        },
      ],
      unmet_criteria: [],
      missing_information: [],
      verification_required: [],
      created_at: "2026-12-07T06:00:00Z",
    });

    renderEligibilityPage();

    expect(await screen.findByText("From your profile")).toBeInTheDocument();
    expect(screen.getByDisplayValue("Odisha")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^Yes$/i }));
    fireEvent.click(
      screen.getByRole("button", { name: /check preliminary eligibility/i })
    );

    await waitFor(() => {
      expect(eligibilityService.checkSchemeEligibility).toHaveBeenCalledWith(
        "odisha-cm-kisan",
        {
          state: "Odisha",
          has_agristack_and_ekyc: true,
        }
      );
    });

    const resultSection = await screen.findByLabelText(
      /eligibility assessment result/i
    );
    expect(within(resultSection).getByText("Preliminary Eligible")).toBeInTheDocument();
    expect(within(resultSection).getByText("Satisfied Criteria")).toBeInTheDocument();
    expect(
      within(resultSection).getByText(
        "Preliminary guidance only, not official approval."
      )
    ).toBeInTheDocument();
  });

  it("renders Preliminary Ineligible and unmet criteria details", async () => {
    eligibilityService.checkSchemeEligibility.mockResolvedValue({
      id: 2,
      scheme_slug: "odisha-cm-kisan",
      outcome: "PRELIMINARY_INELIGIBLE",
      rule_version_used: 1,
      official_source_url: "https://cmkisan.odisha.gov.in",
      explanation_summary: "Preliminary Ineligible: 1 criterion did not match.",
      disclaimer: "Preliminary guidance only, not official approval.",
      matched_criteria: [],
      unmet_criteria: [
        {
          rule_code: "cmkisan_smf_under_2_hectares",
          title: "Under 2 Hectares",
          message: "Landholding exceeds the 2-hectare (~4.94 acre) limit.",
        },
      ],
      missing_information: [],
      verification_required: [],
      created_at: "2026-12-07T06:05:00Z",
    });

    renderEligibilityPage();

    expect(await screen.findByText("From your profile")).toBeInTheDocument();
    fireEvent.click(
      screen.getByRole("button", { name: /check preliminary eligibility/i })
    );

    const resultSection = await screen.findByLabelText(
      /eligibility assessment result/i
    );
    expect(
      within(resultSection).getByText("Preliminary Ineligible")
    ).toBeInTheDocument();
    expect(within(resultSection).getByText("Unmet Criteria")).toBeInTheDocument();
    expect(
      within(resultSection).getByText(
        "Landholding exceeds the 2-hectare (~4.94 acre) limit."
      )
    ).toBeInTheDocument();
  });
});