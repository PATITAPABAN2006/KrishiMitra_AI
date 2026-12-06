import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import SchemeDetailPage from "./SchemeDetailPage";
import SchemesPage from "./SchemesPage";
import * as schemeService from "../services/schemeService";

vi.mock("../services/schemeService", () => ({
  getSchemes: vi.fn(),
  getSchemeDetail: vi.fn(),
}));

const MOCK_SCHEMES = [
  {
    id: 1,
    name: "Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)",
    slug: "pm-kisan",
    short_name: "PM-KISAN",
    scheme_level: "CENTRAL",
    state: "",
    description: "Annual income support for landholding farmer families.",
    benefits: "Rs. 6,000 per year in three installments.",
    official_source_url: "https://pmkisan.gov.in",
    last_verified_at: "2026-12-06",
    version: 1,
  },
  {
    id: 2,
    name: "Odisha CM-KISAN Yojana",
    slug: "odisha-cm-kisan",
    short_name: "CM-KISAN",
    scheme_level: "STATE",
    state: "Odisha",
    description: "Odisha state support for small/marginal and landless farmers.",
    benefits: "Rs. 4,000 per year for small and marginal farmers.",
    official_source_url: "https://cmkisan.odisha.gov.in",
    last_verified_at: "2026-12-06",
    version: 1,
  },
];

describe("Scheme Catalogue & Detail Pages", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders verified schemes and filters by scheme level", async () => {
    schemeService.getSchemes.mockResolvedValue(MOCK_SCHEMES);

    render(
      <MemoryRouter>
        <SchemesPage />
      </MemoryRouter>
    );

    expect(await screen.findByText("PM-KISAN")).toBeInTheDocument();
    expect(screen.getByText("CM-KISAN")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^State$/i }));

    await waitFor(() => {
      expect(schemeService.getSchemes).toHaveBeenCalledWith({ level: "STATE" });
    });
  });

  it("shows empty state when no schemes match", async () => {
    schemeService.getSchemes.mockResolvedValue([]);

    render(
      <MemoryRouter>
        <SchemesPage />
      </MemoryRouter>
    );

    expect(
      await screen.findByRole("heading", { name: /no matching schemes found/i })
    ).toBeInTheDocument();
  });

  it("renders scheme detail, document checklist, and official portal link", async () => {
    schemeService.getSchemeDetail.mockResolvedValue({
      ...MOCK_SCHEMES[1],
      department: "Department of Agriculture, Odisha",
      eligibility_criteria: "Permanent resident of Odisha.",
      required_documents: "Aadhaar Card; Land Records (RoR/Patta)",
      application_process: "Apply online via cmkisan.odisha.gov.in.",
      effective_date: null,
      documents: [
        {
          id: 10,
          title: "Odisha CM-KISAN Benefits Summary",
          document_type: "GUIDELINE",
          language: "en",
          source_url: "https://cmkisan.odisha.gov.in",
          extracted_text: "Supports small/marginal farmers and landless households.",
          last_verified_at: "2026-12-06",
        },
      ],
    });

    render(
      <MemoryRouter initialEntries={["/schemes/odisha-cm-kisan"]}>
        <Routes>
          <Route path="/schemes/:slug" element={<SchemeDetailPage />} />
        </Routes>
      </MemoryRouter>
    );

    expect(
      await screen.findByRole("heading", { name: /Odisha CM-KISAN Yojana/i })
    ).toBeInTheDocument();
    expect(screen.getByText("Aadhaar Card")).toBeInTheDocument();
    expect(screen.getByText("Land Records (RoR/Patta)")).toBeInTheDocument();
    expect(screen.getByText("Odisha CM-KISAN Benefits Summary")).toBeInTheDocument();

    const portalLink = screen.getByRole("link", { name: /open official portal/i });
    expect(portalLink).toHaveAttribute("href", "https://cmkisan.odisha.gov.in");
  });
});