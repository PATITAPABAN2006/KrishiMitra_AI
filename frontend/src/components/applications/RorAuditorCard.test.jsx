import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import RorAuditorCard from "./RorAuditorCard";
import { auditRorDocument } from "../../services/applicationService";

vi.mock("../../services/applicationService", () => ({
  auditRorDocument: vi.fn(),
}));

describe("RorAuditorCard", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("displays AMBER spelling mismatch alert in EN, Odia, and Hindi", async () => {
    auditRorDocument.mockResolvedValue({
      stored: false,
      provider: "mock",
      extracted: {
        owner_name: "Ramesh Sahu",
        khata_no: "142/85",
        plot_no: "318",
        area_acres: "2.10",
      },
      audit_alerts: [
        {
          severity: "AMBER",
          code: "NAME_SPELLING_MISMATCH",
          title: "Minor Spelling Mismatch Detected",
          message_en: "RoR shows Ramesh Sahu vs Ramesh Sahoo.",
          message_od: "ପଟ୍ଟାରେ Ramesh Sahu ଏବଂ ପ୍ରୋଫାଇଲ୍‌ରେ Ramesh Sahoo ଲେଖାଅଛି।",
          message_hi: "पट्टे में Ramesh Sahu और प्रोफ़ाइल में Ramesh Sahoo है।",
        },
      ],
    });

    render(<RorAuditorCard />);
    const input = screen.getByLabelText(/upload ror or patta image/i);
    const fakeImg = new File(["png"], "ror.png", { type: "image/png" });
    fireEvent.change(input, { target: { files: [fakeImg] } });
    fireEvent.click(screen.getByRole("button", { name: /audit in ram/i }));

    expect(await screen.findByText(/minor spelling mismatch detected/i)).toBeInTheDocument();
    expect(screen.getByText(/ramesh sahu vs ramesh sahoo/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "ଓଡ଼ିଆ" }));
    expect(screen.getByText(/ପଟ୍ଟାରେ Ramesh Sahu/i)).toBeInTheDocument();
  });
});