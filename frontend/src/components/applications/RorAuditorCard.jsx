import { useState } from "react";
import { auditRorDocument } from "../../services/applicationService";

const ALERT_STYLES = {
  GREEN:
    "border-emerald-300 bg-emerald-50 text-emerald-900 dark:border-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-200",
  AMBER:
    "border-amber-300 bg-amber-50 text-amber-900 dark:border-amber-700/70 dark:bg-amber-950/40 dark:text-amber-200",
  RED:
    "border-rose-300 bg-rose-50 text-rose-900 dark:border-rose-800 dark:bg-rose-950/40 dark:text-rose-200",
};

export default function RorAuditorCard() {
  const [file, setFile] = useState(null);
  const [expectedName, setExpectedName] = useState("");
  const [alertLang, setAlertLang] = useState("en");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  async function handleAudit(e) {
    e.preventDefault();
    if (!file) {
      setError("Please select a RoR / Patta image (.jpg, .png, or .webp).");
      return;
    }
    setError("");
    setResult(null);
    setLoading(true);
    try {
      const data = await auditRorDocument(file, expectedName);
      setResult(data);
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          "Could not audit this image. Try a clearer photo of your RoR / Patta."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="rounded-2xl border border-emerald-200 bg-white p-5 shadow-sm dark:border-emerald-900/60 dark:bg-slate-900">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <span className="text-[11px] font-semibold uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
            Zero-Storage RAM Audit • Never Saved
          </span>
          <h2 className="text-lg font-bold text-slate-900 dark:text-white">
            RoR / ପଟ୍ଟା Pre-Check Scanner
          </h2>
          <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">
            Catch spelling mismatches or acreage differences before visiting a CSC / Jan Seva Kendra.
          </p>
        </div>

        <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs dark:border-slate-700 dark:bg-slate-800">
          {[
            { code: "en", label: "EN" },
            { code: "od", label: "ଓଡ଼ିଆ" },
            { code: "hi", label: "हिन्दी" },
          ].map((item) => (
            <button
              key={item.code}
              type="button"
              onClick={() => setAlertLang(item.code)}
              className={`cursor-pointer rounded-md px-2.5 py-1 font-semibold transition ${
                alertLang === item.code
                  ? "bg-emerald-700 text-white"
                  : "text-slate-600 hover:text-slate-900 dark:text-slate-300"
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>

      <p className="mt-3 rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-xs text-amber-900 dark:border-amber-700/60 dark:bg-amber-950/30 dark:text-amber-200">
        <strong>Safety Warning:</strong> Upload <strong>ONLY</strong> your land record (RoR / ପଟ୍ଟା).{" "}
        <strong>Never</strong> upload Aadhaar, PAN, Bank Passbook, or OTP screenshots.
      </p>

      <form onSubmit={handleAudit} className="mt-4 grid gap-3 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
        <label className="block text-xs font-medium text-slate-700 dark:text-slate-200">
          RoR / Patta Image (max 5 MB)
          <input
            type="file"
            accept="image/jpeg,image/png,image/webp,.jpg,.jpeg,.png,.webp"
            onChange={(e) => {
              setFile(e.target.files?.[0] || null);
              setError("");
            }}
            aria-label="Upload RoR or Patta image"
            className="mt-1 block w-full cursor-pointer rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-xs text-slate-800 file:mr-2 file:rounded-lg file:border-0 file:bg-emerald-700 file:px-2.5 file:py-1 file:text-xs file:font-semibold file:text-white dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
          />
        </label>

        <label className="block text-xs font-medium text-slate-700 dark:text-slate-200">
          Expected Name (optional — defaults to profile)
          <input
            type="text"
            value={expectedName}
            onChange={(e) => setExpectedName(e.target.value)}
            placeholder="e.g., Ramesh Sahoo"
            className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-emerald-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
          />
        </label>

        <button
          type="submit"
          disabled={loading || !file}
          className="cursor-pointer rounded-xl bg-emerald-700 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-800 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {loading ? "Auditing..." : "Audit in RAM"}
        </button>
      </form>

      {error && (
        <div
          role="alert"
          className="mt-3 rounded-xl border border-rose-300 bg-rose-50 px-4 py-2.5 text-xs text-rose-800 dark:border-rose-800 dark:bg-rose-950/40 dark:text-rose-200"
        >
          {error}
        </div>
      )}

      {result && (
        <div className="mt-4 space-y-3 border-t border-slate-200 pt-4 dark:border-slate-800">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-semibold text-emerald-700 dark:text-emerald-400">
              Audit Complete • Stored: NO (RAM discarded)
            </span>
            <span className="rounded-md border border-slate-300 px-2 py-0.5 font-semibold uppercase text-slate-600 dark:border-slate-700 dark:text-slate-300">
              {result.provider}
            </span>
          </div>

          {/* Extracted Summary */}
          <dl className="grid grid-cols-2 gap-2 rounded-xl bg-slate-50 p-3 text-xs sm:grid-cols-3 dark:bg-slate-800/60">
            <div>
              <dt className="text-slate-500 dark:text-slate-400">Owner Name</dt>
              <dd className="font-semibold text-slate-900 dark:text-white">
                {result.extracted?.owner_name || "—"}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500 dark:text-slate-400">Khata / Plot</dt>
              <dd className="font-semibold text-slate-900 dark:text-white">
                {result.extracted?.khata_no || "—"} / {result.extracted?.plot_no || "—"}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500 dark:text-slate-400">Area (Acres)</dt>
              <dd className="font-semibold text-slate-900 dark:text-white">
                {result.extracted?.area_acres || "—"}
              </dd>
            </div>
          </dl>

          {/* Alerts */}
          <div className="space-y-2">
            {(result.audit_alerts || []).map((alert) => {
              const msg =
                alertLang === "od"
                  ? alert.message_od
                  : alertLang === "hi"
                    ? alert.message_hi
                    : alert.message_en;
              return (
                <div
                  key={alert.code}
                  className={`rounded-xl border px-3.5 py-2.5 text-xs ${
                    ALERT_STYLES[alert.severity] || ALERT_STYLES.AMBER
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold">{alert.title}</span>
                    <span className="text-[10px] font-bold uppercase tracking-wider">
                      {alert.severity}
                    </span>
                  </div>
                  <p className="mt-1 leading-relaxed">{msg}</p>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}