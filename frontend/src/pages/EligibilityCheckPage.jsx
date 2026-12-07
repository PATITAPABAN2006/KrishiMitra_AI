import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { MotionConfig, motion } from "framer-motion";
import { SubmitButton } from "../components/ui/FormControls";
import StatusAlert from "../components/ui/StatusAlert";
import { fadeUp, stagger } from "../components/ui/motionPresets";
import { glassCard } from "../components/ui/styles";
import {
  checkSchemeEligibility,
  getEligibilityHistory,
  getEligibilityQuestions,
} from "../services/eligibilityService";
import { extractApiError } from "../utils/apiError";

const OUTCOME_STYLES = {
  PRELIMINARY_ELIGIBLE: {
    label: "Preliminary Eligible",
    box: "border-emerald-500/40 bg-emerald-500/10 text-emerald-900 dark:text-emerald-100",
    badge: "bg-emerald-600 text-white",
  },
  PRELIMINARY_INELIGIBLE: {
    label: "Preliminary Ineligible",
    box: "border-rose-500/40 bg-rose-500/10 text-rose-900 dark:text-rose-100",
    badge: "bg-rose-600 text-white",
  },
  INSUFFICIENT_INFORMATION: {
    label: "Insufficient Information",
    box: "border-sky-500/40 bg-sky-500/10 text-sky-900 dark:text-sky-100",
    badge: "bg-sky-600 text-white",
  },
  OFFICIAL_VERIFICATION_REQUIRED: {
    label: "Official Verification Required",
    box: "border-amber-500/40 bg-amber-500/10 text-amber-900 dark:text-amber-100",
    badge: "bg-amber-600 text-white",
  },
};

function initializeAnswers(questions) {
  const initial = {};
  for (const q of questions) {
    if (q.current_value === null || q.current_value === undefined) {
      initial[q.field_name] = "";
    } else if (q.input_type === "BOOLEAN") {
      initial[q.field_name] = String(q.current_value);
    } else if (q.input_type === "LIST" && Array.isArray(q.current_value)) {
      initial[q.field_name] = q.current_value.join(", ");
    } else {
      initial[q.field_name] = String(q.current_value);
    }
  }
  return initial;
}

function formatPayloadAnswers(questions, rawAnswers) {
  const formatted = {};
  for (const q of questions) {
    const raw = rawAnswers[q.field_name];
    if (raw === undefined || raw === null || String(raw).trim() === "") {
      continue;
    }
    if (q.input_type === "BOOLEAN") {
      formatted[q.field_name] = raw === "true";
    } else if (q.input_type === "LIST") {
      const items = String(raw)
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean);
      if (items.length > 0) formatted[q.field_name] = items;
    } else {
      formatted[q.field_name] = String(raw).trim();
    }
  }
  return formatted;
}

function CriteriaList({ title, items, accentClass, icon }) {
  if (!items || items.length === 0) return null;
  return (
    <div className={`p-4 sm:p-5 ${glassCard}`}>
      <h3 className="text-sm font-semibold tracking-tight">{title}</h3>
      <ul className="mt-3 space-y-2.5 text-sm">
        {items.map((item, idx) => (
          <li key={`${item.rule_code || item.title}-${idx}`} className="flex items-start gap-2.5">
            <span
              aria-hidden="true"
              className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-xs font-bold ${accentClass}`}
            >
              {icon}
            </span>
            <div>
              <p className="font-medium">{item.title}</p>
              <p className="text-xs text-slate-600 dark:text-slate-300">
                {item.message || item.question_prompt}
              </p>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function EligibilityCheckPage() {
  const { slug } = useParams();
  const [schemeMeta, setSchemeMeta] = useState({ scheme_name: "", rule_version: 0 });
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [history, setHistory] = useState([]);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;

    const timer = setTimeout(() => {
      setLoading(true);
      setError("");

      Promise.allSettled([
        getEligibilityQuestions(slug),
        getEligibilityHistory(slug),
      ])
        .then(([qRes, hRes]) => {
          if (cancelled) return;

          if (qRes.status === "fulfilled") {
            const data = qRes.value;
            const list = Array.isArray(data.questions) ? data.questions : [];
            setSchemeMeta({
              scheme_name: data.scheme_name || slug,
              rule_version: data.rule_version || 0,
            });
            setQuestions(list);
            setAnswers(initializeAnswers(list));
          } else {
            setError(extractApiError(qRes.reason, "Could not load eligibility questions."));
          }

          if (hRes.status === "fulfilled" && Array.isArray(hRes.value)) {
            setHistory(hRes.value);
          }
        })
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    }, 0);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [slug]);

  function updateAnswer(fieldName, value) {
    setAnswers((prev) => ({ ...prev, [fieldName]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setChecking(true);

    try {
      const payloadAnswers = formatPayloadAnswers(questions, answers);
      const assessment = await checkSchemeEligibility(slug, payloadAnswers);
      setResult(assessment);
      setHistory((prev) => [assessment, ...prev]);
    } catch (err) {
      setError(extractApiError(err, "Failed to evaluate eligibility."));
    } finally {
      setChecking(false);
    }
  }

  if (loading) {
    return (
      <div role="status" className="space-y-4">
        <span className="sr-only">Loading eligibility questionnaire...</span>
        {["h-36", "h-64", "h-40"].map((height, idx) => (
          <div
            key={`${height}-${idx}`}
            aria-hidden="true"
            className={`animate-pulse motion-reduce:animate-none ${height} ${glassCard}`}
          />
        ))}
      </div>
    );
  }

  const outcomeStyle = result
    ? OUTCOME_STYLES[result.outcome] || OUTCOME_STYLES.OFFICIAL_VERIFICATION_REQUIRED
    : null;

  return (
    <MotionConfig reducedMotion="user">
      <motion.div
        variants={stagger}
        initial="hidden"
        animate="show"
        className="space-y-6 text-slate-900 dark:text-slate-100"
      >
        <nav aria-label="Breadcrumb" className="flex items-center gap-2 text-sm text-slate-500 dark:text-slate-400">
          <Link to={`/schemes/${slug}`} className="font-medium text-emerald-700 hover:underline dark:text-emerald-400">
            ← Back to Scheme Details
          </Link>
          <span aria-hidden="true">/</span>
          <span className="truncate font-medium text-slate-700 dark:text-slate-200">
            Eligibility Check
          </span>
        </nav>

        <motion.header
          variants={fadeUp}
          className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-emerald-950 via-emerald-900 to-teal-800 p-6 text-white shadow-xl shadow-emerald-950/20 sm:p-8"
        >
          <div aria-hidden="true" className="pointer-events-none absolute -right-16 -top-20 h-64 w-64 rounded-full bg-amber-300/20 blur-3xl" />
          <div className="relative">
            <span className="inline-block rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs font-medium backdrop-blur-md">
              Deterministic Rule Check • Rule v{schemeMeta.rule_version}
            </span>
            <h1 className="mt-3 text-2xl font-semibold tracking-tight sm:text-3xl">
              Check Preliminary Eligibility: {schemeMeta.scheme_name}
            </h1>
            <p className="mt-2 max-w-2xl text-sm text-emerald-100/85">
              Values saved in your Farmer Profile are pre-filled below. Answer or update any remaining questions to see a clear criterion-by-criterion result.
            </p>
          </div>
        </motion.header>

        <StatusAlert type="error" message={error} />

        <form onSubmit={handleSubmit} className="space-y-4">
          {questions.map((q, index) => {
            const val = answers[q.field_name] ?? "";
            const inputId = `q-${q.field_name}`;
            return (
              <motion.div key={q.field_name} variants={fadeUp} className={`p-5 ${glassCard}`}>
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="max-w-2xl">
                    <span className="text-xs font-semibold uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
                      Question {index + 1} • {q.title}
                    </span>
                    <label
                      htmlFor={inputId}
                      className="mt-1 block text-base font-medium text-slate-900 dark:text-slate-100"
                    >
                      {q.question_prompt}
                    </label>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {q.from_profile && (
                      <span className="rounded-md bg-emerald-500/15 px-2.5 py-1 text-xs font-medium text-emerald-800 dark:text-emerald-200">
                        From your profile
                      </span>
                    )}
                    {q.rule_category === "VERIFICATION" && (
                      <span className="rounded-md bg-amber-500/15 px-2.5 py-1 text-xs font-medium text-amber-800 dark:text-amber-200">
                        Official check
                      </span>
                    )}
                  </div>
                </div>

                <div className="mt-4">
                  {q.input_type === "BOOLEAN" ? (
                    <div className="flex flex-wrap gap-2" role="group" aria-label={q.question_prompt}>
                      {[
                        { value: "true", label: "Yes" },
                        { value: "false", label: "No" },
                        { value: "", label: "Not sure / Clear" },
                      ].map((opt) => {
                        const selected = val === opt.value;
                        return (
                          <button
                            key={opt.label}
                            type="button"
                            aria-pressed={selected}
                            onClick={() => updateAnswer(q.field_name, opt.value)}
                            className={`min-h-11 cursor-pointer rounded-xl px-4 py-2 text-sm font-semibold transition focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500 ${
                              selected
                                ? "bg-emerald-700 text-white shadow-sm"
                                : "border border-slate-300 bg-white/80 text-slate-700 hover:bg-slate-100 dark:border-white/10 dark:bg-slate-950/60 dark:text-slate-200 dark:hover:bg-white/10"
                            }`}
                          >
                            {opt.label}
                          </button>
                        );
                      })}
                    </div>
                  ) : q.input_type === "CHOICE" && q.choices?.length > 0 ? (
                    <select
                      id={inputId}
                      value={val}
                      onChange={(e) => updateAnswer(q.field_name, e.target.value)}
                      className="block min-h-12 w-full max-w-md cursor-pointer rounded-xl border border-slate-300 bg-white/90 px-3.5 text-sm text-slate-900 focus:border-emerald-600 focus:outline-none focus:ring-4 focus:ring-emerald-500/20 dark:border-white/10 dark:bg-slate-950/60 dark:text-slate-100"
                    >
                      <option value="">Select an option</option>
                      {q.choices.map((choice) => (
                        <option key={choice} value={choice}>
                          {choice}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <input
                      id={inputId}
                      type={q.input_type === "NUMBER" ? "number" : "text"}
                      step={q.input_type === "NUMBER" ? "0.01" : undefined}
                      inputMode={q.input_type === "NUMBER" ? "decimal" : undefined}
                      value={val}
                      onChange={(e) => updateAnswer(q.field_name, e.target.value)}
                      placeholder={
                        q.input_type === "LIST"
                          ? "e.g. Paddy, Groundnut (comma-separated)"
                          : q.input_type === "NUMBER"
                          ? "e.g. 2.50"
                          : "Enter your answer"
                      }
                      className="block min-h-12 w-full max-w-md rounded-xl border border-slate-300 bg-white/90 px-3.5 text-sm text-slate-900 focus:border-emerald-600 focus:outline-none focus:ring-4 focus:ring-emerald-500/20 dark:border-white/10 dark:bg-slate-950/60 dark:text-slate-100"
                    />
                  )}
                </div>
              </motion.div>
            );
          })}

          <div className="flex justify-end">
            <SubmitButton busy={checking} busyLabel="Evaluating rules..." className="w-full sm:w-auto">
              Check Preliminary Eligibility
            </SubmitButton>
          </div>
        </form>

        {result && outcomeStyle && (
          <motion.section
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            aria-label="Eligibility assessment result"
            className="space-y-4"
          >
            <div className={`rounded-2xl border p-5 sm:p-6 ${outcomeStyle.box}`}>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <span className={`rounded-full px-3.5 py-1 text-xs font-bold uppercase tracking-wider ${outcomeStyle.badge}`}>
                  {outcomeStyle.label}
                </span>
                <span className="text-xs font-medium opacity-80">
                  Evaluated with Rule v{result.rule_version_used}
                </span>
              </div>
              <p className="mt-3 text-base font-semibold">{result.explanation_summary}</p>
              <p className="mt-2 text-xs opacity-85">{result.disclaimer}</p>
              {result.official_source_url && (
                <a
                  href={result.official_source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  referrerPolicy="no-referrer"
                  className="mt-4 inline-flex items-center rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 dark:bg-white dark:text-slate-950"
                >
                  Open Official Portal ↗
                </a>
              )}
            </div>

            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <CriteriaList
                title="Satisfied Criteria"
                items={result.matched_criteria}
                accentClass="bg-emerald-500/20 text-emerald-700 dark:text-emerald-300"
                icon="✓"
              />
              <CriteriaList
                title="Unmet Criteria"
                items={result.unmet_criteria}
                accentClass="bg-rose-500/20 text-rose-700 dark:text-rose-300"
                icon="✕"
              />
              <CriteriaList
                title="Missing Information"
                items={result.missing_information}
                accentClass="bg-sky-500/20 text-sky-700 dark:text-sky-300"
                icon="?"
              />
              <CriteriaList
                title="Official Verification Required"
                items={result.verification_required}
                accentClass="bg-amber-500/20 text-amber-700 dark:text-amber-300"
                icon="!"
              />
            </div>
          </motion.section>
        )}

        {history.length > 0 && (
          <section aria-label="Recent checks for this scheme" className={`p-5 ${glassCard}`}>
            <h2 className="text-sm font-semibold tracking-tight">
              Your Recent Checks ({history.length})
            </h2>
            <ul className="mt-3 divide-y divide-slate-900/10 text-sm dark:divide-white/10">
              {history.slice(0, 5).map((item) => {
                const st = OUTCOME_STYLES[item.outcome] || OUTCOME_STYLES.OFFICIAL_VERIFICATION_REQUIRED;
                return (
                  <li key={item.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                    <span className={`rounded-md px-2.5 py-0.5 text-xs font-semibold ${st.badge}`}>
                      {st.label}
                    </span>
                    <span className="text-xs text-slate-500 dark:text-slate-400">
                      Rule v{item.rule_version_used} • {new Date(item.created_at).toLocaleString()}
                    </span>
                  </li>
                );
              })}
            </ul>
          </section>
        )}
      </motion.div>
    </MotionConfig>
  );
}