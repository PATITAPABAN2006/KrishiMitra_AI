import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import RorAuditorCard from "../components/applications/RorAuditorCard";
import {
  createApplicationDraft,
  deleteApplicationDraft,
  downloadDraftPdf,
  generateQuickFillToken,
  listApplicationDrafts,
  listApplicationTemplates,
  revokeQuickFillToken,
  updateApplicationDraft,
} from "../services/applicationService";

const STATUS_STYLES = {
  READY_FOR_SUBMISSION:
    "border-emerald-300 bg-emerald-50 text-emerald-800 dark:border-emerald-700/60 dark:bg-emerald-900/30 dark:text-emerald-200",
  DRAFT:
    "border-amber-300 bg-amber-50 text-amber-800 dark:border-amber-700/60 dark:bg-amber-900/30 dark:text-amber-200",
  ARCHIVED:
    "border-slate-300 bg-slate-100 text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300",
};

export default function ApplicationsPage() {
  const [templates, setTemplates] = useState([]);
  const [drafts, setDrafts] = useState([]);
  const [activeDraft, setActiveDraft] = useState(null);
  const [formAnswers, setFormAnswers] = useState({});
  const [checklist, setChecklist] = useState({});
  const [disclaimerAck, setDisclaimerAck] = useState(false);
  const [stepNum, setStepNum] = useState(1);

  const [quickFillInfo, setQuickFillInfo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [confirmDeleteId, setConfirmDeleteId] = useState(null);

  const refreshData = useCallback(async () => {
    const [tpls, drfts] = await Promise.all([
      listApplicationTemplates(),
      listApplicationDrafts(),
    ]);
    setTemplates(Array.isArray(tpls) ? tpls : []);
    setDrafts(Array.isArray(drfts) ? drfts : []);
  }, []);

  useEffect(() => {
    let active = true;
    async function init() {
      try {
        const [tpls, drfts] = await Promise.all([
          listApplicationTemplates(),
          listApplicationDrafts(),
        ]);
        if (active) {
          setTemplates(Array.isArray(tpls) ? tpls : []);
          setDrafts(Array.isArray(drfts) ? drfts : []);
        }
      } catch {
        if (active) setError("Could not load guided application templates.");
      } finally {
        if (active) setLoading(false);
      }
    }
    init();
    return () => {
      active = false;
    };
  }, []);

  function openDraft(draft) {
    setActiveDraft(draft);
    setFormAnswers({ ...(draft.answers || {}) });
    setChecklist({ ...(draft.checklist_state || {}) });
    setDisclaimerAck(Boolean(draft.disclaimer_acknowledged));
    setStepNum(draft.current_step || 1);
    setQuickFillInfo(null);
    setError("");
    setNotice("");
  }

  async function handleStartDraft(schemeSlug) {
    setError("");
    setNotice("");
    setBusy(true);
    try {
      const created = await createApplicationDraft(schemeSlug);
      await refreshData();
      openDraft(created);
      setNotice("Draft created and prefilled with your non-PII profile details.");
    } catch (err) {
      setError(err?.response?.data?.detail || "Could not start draft.");
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveDraft(nextStepOverride = null) {
    if (!activeDraft) return;
    setError("");
    setNotice("");
    setBusy(true);
    const targetStep = nextStepOverride ?? stepNum;
    try {
      const updated = await updateApplicationDraft(activeDraft.id, {
        current_step: targetStep,
        answers: formAnswers,
        checklist_state: checklist,
        disclaimer_acknowledged: disclaimerAck,
      });
      setActiveDraft(updated);
      setFormAnswers({ ...(updated.answers || {}) });
      setChecklist({ ...(updated.checklist_state || {}) });
      setStepNum(targetStep);
      await refreshData();
      setNotice("Saved! Zero-PII check passed.");
    } catch (err) {
      setError(
        err?.response?.data?.detail || "Could not save draft. Remove any sensitive numbers and retry."
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleExportPdf(draft) {
    setError("");
    setNotice("");
    setBusy(true);
    try {
      await downloadDraftPdf(draft.id, draft.scheme_slug);
      setNotice("Ready-to-Apply PDF downloaded with a fresh 24-hour QR code.");
      await refreshData();
    } catch (err) {
      setError(err?.message || "Could not download PDF.");
    } finally {
      setBusy(false);
    }
  }

  async function handleGenerateLink() {
    if (!activeDraft) return;
    setError("");
    setNotice("");
    setBusy(true);
    try {
      const data = await generateQuickFillToken(activeDraft.id);
      setQuickFillInfo(data);
      setActiveDraft((prev) => (prev ? { ...prev, has_active_quick_fill: true } : prev));
      await refreshData();
      setNotice("24-hour Quick-Fill link generated (older links revoked).");
    } catch (err) {
      setError(err?.response?.data?.detail || "Could not generate Quick-Fill link.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRevokeLink() {
    if (!activeDraft) return;
    setError("");
    setNotice("");
    setBusy(true);
    try {
      await revokeQuickFillToken(activeDraft.id);
      setQuickFillInfo(null);
      setActiveDraft((prev) => (prev ? { ...prev, has_active_quick_fill: false } : prev));
      await refreshData();
      setNotice("Active Quick-Fill link revoked immediately.");
    } catch (err) {
      setError(err?.response?.data?.detail || "Could not revoke link.");
    } finally {
      setBusy(false);
    }
  }

  async function handleDeleteDraft(draftId) {
    setError("");
    setNotice("");
    setBusy(true);
    try {
      await deleteApplicationDraft(draftId);
      setConfirmDeleteId(null);
      if (activeDraft?.id === draftId) setActiveDraft(null);
      await refreshData();
      setNotice("Draft deleted.");
    } catch (err) {
      setError(err?.response?.data?.detail || "Could not delete draft.");
    } finally {
      setBusy(false);
    }
  }

  if (loading) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300">
        Loading guided application templates...
      </div>
    );
  }

  const steps = activeDraft?.template_detail?.steps || [];
  const activeStep = steps.find((s) => s.step_number === stepNum) || steps[0];
  const fullQuickFillUrl = quickFillInfo
    ? `${window.location.origin}${quickFillInfo.quick_fill_path}`
    : "";

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
            Guided Preparation • Zero-PII Safe
          </p>
          <h1 className="mt-1 text-2xl font-bold text-slate-900 dark:text-white sm:text-3xl">
            {activeDraft ? activeDraft.template_detail?.title : "Guided Applications"}
          </h1>
        </div>
        {activeDraft && (
          <button
            type="button"
            onClick={() => {
              setActiveDraft(null);
              setQuickFillInfo(null);
              setError("");
              setNotice("");
            }}
            className="cursor-pointer rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            ← Back to All Drafts
          </button>
        )}
      </div>

      {/* Zero-PII Banner */}
      <div className="rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-xs text-amber-900 dark:border-amber-700/60 dark:bg-amber-950/40 dark:text-amber-200">
        <strong>Zero-PII Protection:</strong> Prepare non-sensitive details only. Never enter Aadhaar, bank account numbers, IFSC codes, OTPs, or portal passwords — carry originals physically to CSC / Jan Seva Kendra.
      </div>

      {error && (
        <div
          role="alert"
          className="rounded-xl border border-rose-300 bg-rose-50 px-4 py-3 text-sm text-rose-800 dark:border-rose-800 dark:bg-rose-950/40 dark:text-rose-200"
        >
          {error}
        </div>
      )}

      {notice && (
        <div
          role="status"
          className="rounded-xl border border-emerald-300 bg-emerald-50 px-4 py-3 text-sm text-emerald-900 dark:border-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-200"
        >
          {notice}
        </div>
      )}

      {!activeDraft ? (
        <>
          {/* Templates */}
          <section>
            <h2 className="text-lg font-semibold text-slate-900 dark:text-white">
              Start a Ready-to-Apply Prep Sheet
            </h2>
            <div className="mt-3 grid gap-4 md:grid-cols-3">
              {templates.map((tpl) => (
                <article
                  key={tpl.id}
                  className="flex flex-col rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
                >
                  <span className="text-[11px] font-semibold uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
                    ~{tpl.estimated_minutes} min • {tpl.steps?.length || 0} steps
                  </span>
                  <h3 className="mt-1.5 text-base font-bold text-slate-900 dark:text-white">
                    {tpl.title}
                  </h3>
                  <p className="mt-2 flex-1 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
                    {tpl.summary}
                  </p>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => handleStartDraft(tpl.scheme_slug)}
                    className="mt-4 w-full cursor-pointer rounded-xl bg-emerald-700 px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-800 disabled:opacity-50"
                  >
                    Start Prep Sheet
                  </button>
                </article>
              ))}
            </div>
          </section>

          {/* Saved Drafts */}
          <section>
            <h2 className="text-lg font-semibold text-slate-900 dark:text-white">
              Your Saved Drafts ({drafts.length})
            </h2>
            {drafts.length === 0 ? (
              <p className="mt-2 rounded-2xl border border-dashed border-slate-300 bg-white p-6 text-sm text-slate-500 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-400">
                No drafts yet. Pick a scheme above to generate your prefilled Prep Sheet and QR code.
              </p>
            ) : (
              <div className="mt-3 space-y-3">
                {drafts.map((draft) => (
                  <div
                    key={draft.id}
                    className="flex flex-col gap-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row sm:items-center sm:justify-between dark:border-slate-800 dark:bg-slate-900"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="font-semibold text-slate-900 dark:text-white">
                          {draft.template_detail?.title || draft.scheme_slug}
                        </h3>
                        <span
                          className={`rounded-md border px-2 py-0.5 text-[10px] font-bold uppercase ${
                            STATUS_STYLES[draft.status] || STATUS_STYLES.DRAFT
                          }`}
                        >
                          {draft.status.replaceAll("_", " ")}
                        </span>
                      </div>
                      <div className="mt-2 flex items-center gap-3">
                        <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                          <div
                            className="h-full rounded-full bg-emerald-600 transition-all"
                            style={{ width: `${draft.completion_percent}%` }}
                          />
                        </div>
                        <span className="shrink-0 text-xs font-semibold text-slate-700 dark:text-slate-300">
                          {draft.completion_percent}%
                        </span>
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        onClick={() => openDraft(draft)}
                        className="cursor-pointer rounded-lg bg-emerald-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-800"
                      >
                        Open Wizard
                      </button>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => handleExportPdf(draft)}
                        className="cursor-pointer rounded-lg border border-emerald-600 px-3 py-1.5 text-xs font-semibold text-emerald-700 hover:bg-emerald-50 dark:border-emerald-500 dark:text-emerald-300 dark:hover:bg-emerald-950/50"
                      >
                        QR PDF
                      </button>
                      {confirmDeleteId === draft.id ? (
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => handleDeleteDraft(draft.id)}
                            className="cursor-pointer rounded-lg bg-rose-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-rose-700"
                          >
                            Confirm Delete
                          </button>
                          <button
                            type="button"
                            onClick={() => setConfirmDeleteId(null)}
                            className="cursor-pointer rounded-lg border border-slate-300 px-2 py-1.5 text-xs text-slate-600 dark:border-slate-700 dark:text-slate-300"
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <button
                          type="button"
                          onClick={() => setConfirmDeleteId(draft.id)}
                          className="cursor-pointer rounded-lg border border-rose-200 px-2.5 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-50 dark:border-rose-900 dark:text-rose-300 dark:hover:bg-rose-950/40"
                        >
                          Delete
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
          <RorAuditorCard />
        </>
      ) : (
        /* Wizard View */
        <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:p-6">
            {/* Progress */}
            <div className="flex items-center justify-between text-xs font-semibold text-slate-600 dark:text-slate-300">
              <span>Completion Progress</span>
              <span>{activeDraft.completion_percent}%</span>
            </div>
            <div className="mt-1.5 h-2.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
              <div
                className="h-full rounded-full bg-emerald-600 transition-all"
                style={{ width: `${activeDraft.completion_percent}%` }}
              />
            </div>

            {/* Step Tabs */}
            <div className="mt-5 flex flex-wrap gap-2" role="tablist" aria-label="Application steps">
              {steps.map((s) => {
                const selected = s.step_number === stepNum;
                return (
                  <button
                    key={s.step_number}
                    type="button"
                    role="tab"
                    aria-selected={selected}
                    onClick={() => setStepNum(s.step_number)}
                    className={`cursor-pointer rounded-lg border px-3 py-1.5 text-xs font-semibold transition ${
                      selected
                        ? "border-emerald-700 bg-emerald-700 text-white"
                        : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                    }`}
                  >
                    Step {s.step_number}: {s.title}
                  </button>
                );
              })}
            </div>

            {/* Active Step Body */}
            {activeStep && (
              <div className="mt-6 space-y-4">
                <div>
                  <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                    {activeStep.title}
                  </h2>
                  {activeStep.title_od && (
                    <p className="text-xs text-emerald-700 dark:text-emerald-400">
                      {activeStep.title_od} {activeStep.title_hi ? `• ${activeStep.title_hi}` : ""}
                    </p>
                  )}
                  <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
                    {activeStep.instruction}
                  </p>
                </div>

                {activeStep.field_schema?.length > 0 && (
                  <div className="grid gap-4 sm:grid-cols-2">
                    {activeStep.field_schema.map((field) => (
                      <label key={field.key} className="block text-sm">
                        <span className="font-medium text-slate-800 dark:text-slate-200">
                          {field.label}
                          {field.required && <span className="ml-1 text-rose-600">*</span>}
                        </span>
                        {field.type === "select" ? (
                          <select
                            value={formAnswers[field.key] || ""}
                            onChange={(e) =>
                              setFormAnswers((prev) => ({
                                ...prev,
                                [field.key]: e.target.value,
                              }))
                            }
                            className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-emerald-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
                          >
                            <option value="">Select...</option>
                            {(field.options || []).map((opt) => (
                              <option key={opt} value={opt}>
                                {opt}
                              </option>
                            ))}
                          </select>
                        ) : (
                          <input
                            type="text"
                            value={formAnswers[field.key] || ""}
                            onChange={(e) =>
                              setFormAnswers((prev) => ({
                                ...prev,
                                [field.key]: e.target.value,
                              }))
                            }
                            className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-emerald-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
                          />
                        )}
                      </label>
                    ))}
                  </div>
                )}

                {activeStep.documents_to_carry?.length > 0 && (
                  <div className="space-y-2.5">
                    {activeStep.documents_to_carry.map((doc) => (
                      <label
                        key={doc}
                        className="flex cursor-pointer items-start gap-3 rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm dark:border-slate-700 dark:bg-slate-800/60"
                      >
                        <input
                          type="checkbox"
                          checked={Boolean(checklist[doc])}
                          onChange={(e) =>
                            setChecklist((prev) => ({
                              ...prev,
                              [doc]: e.target.checked,
                            }))
                          }
                          className="mt-0.5 h-4 w-4 accent-emerald-700"
                        />
                        <span className="text-slate-800 dark:text-slate-100">{doc}</span>
                      </label>
                    ))}

                    <label className="mt-3 flex cursor-pointer items-start gap-3 rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900 dark:border-amber-700/60 dark:bg-amber-950/30 dark:text-amber-200">
                      <input
                        type="checkbox"
                        checked={disclaimerAck}
                        onChange={(e) => setDisclaimerAck(e.target.checked)}
                        className="mt-0.5 h-4 w-4 accent-amber-600"
                      />
                      <span>
                        I understand KrishiMitra AI prepares a Ready-to-Apply draft only — I must verify and submit officially on the government portal or at CSC / Bank.
                      </span>
                    </label>
                  </div>
                )}

                <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-4 dark:border-slate-800">
                  <button
                    type="button"
                    disabled={stepNum <= 1 || busy}
                    onClick={() => setStepNum((s) => Math.max(1, s - 1))}
                    className="cursor-pointer rounded-xl border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                  >
                    Previous
                  </button>
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => handleSaveDraft()}
                      className="cursor-pointer rounded-xl border border-emerald-700 px-4 py-2 text-sm font-semibold text-emerald-700 hover:bg-emerald-50 disabled:opacity-50 dark:border-emerald-500 dark:text-emerald-300 dark:hover:bg-emerald-950/50"
                    >
                      Save Step
                    </button>
                    {stepNum < steps.length && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => handleSaveDraft(stepNum + 1)}
                        className="cursor-pointer rounded-xl bg-emerald-700 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
                      >
                        Save &amp; Next →
                      </button>
                    )}
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Right Hand-off Actions Card */}
          <aside className="space-y-4">
            <div className="rounded-2xl border border-emerald-200 bg-white p-5 shadow-sm dark:border-emerald-900/60 dark:bg-slate-900">
              <h3 className="text-base font-bold text-slate-900 dark:text-white">
                Cafe / CSC Hand-Off
              </h3>
              <p className="mt-1.5 text-xs text-slate-600 dark:text-slate-300">
                Export a 1-page A4 PDF with a scannable vector QR code linking to a 24-hour, non-PII 1-tap Copy Sheet.
              </p>

              <button
                type="button"
                disabled={busy}
                onClick={() => handleExportPdf(activeDraft)}
                className="mt-4 w-full cursor-pointer rounded-xl bg-emerald-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
              >
                Download Ready-to-Apply PDF (QR)
              </button>

              <button
                type="button"
                disabled={busy}
                onClick={handleGenerateLink}
                className="mt-2.5 w-full cursor-pointer rounded-xl border border-slate-300 bg-slate-50 px-4 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-100 disabled:opacity-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
              >
                Generate 24h Quick-Fill Link
              </button>

              {(quickFillInfo || activeDraft.has_active_quick_fill) && (
                <div className="mt-4 space-y-2 rounded-xl border border-amber-300/70 bg-amber-50 p-3 text-xs dark:border-amber-700/50 dark:bg-amber-950/30">
                  {quickFillInfo ? (
                    <>
                      <p className="font-semibold text-amber-900 dark:text-amber-200">
                        Active Quick-Fill Link Ready
                      </p>
                      <Link
                        to={quickFillInfo.quick_fill_path}
                        className="block break-all font-medium text-emerald-700 underline dark:text-emerald-300"
                      >
                        {fullQuickFillUrl}
                      </Link>
                    </>
                  ) : (
                    <p className="text-amber-900 dark:text-amber-200">
                      An active QR / Quick-Fill link exists for this draft.
                    </p>
                  )}
                  <button
                    type="button"
                    disabled={busy}
                    onClick={handleRevokeLink}
                    className="w-full cursor-pointer rounded-lg border border-rose-300 bg-white px-3 py-1.5 font-semibold text-rose-700 hover:bg-rose-50 dark:border-rose-800 dark:bg-slate-900 dark:text-rose-300"
                  >
                    Revoke Active Link
                  </button>
                </div>
              )}

              {activeDraft.template_detail?.official_portal_url && (
                <a
                  href={activeDraft.template_detail.official_portal_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  referrerPolicy="no-referrer"
                  className="mt-4 block text-center text-xs font-semibold text-emerald-700 hover:underline dark:text-emerald-400"
                >
                  Open Official Portal ↗
                </a>
              )}
            </div>
          </aside>
        </div>
      )}
    </div>
  );
}