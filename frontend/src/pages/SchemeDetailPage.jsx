import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { MotionConfig, motion } from "framer-motion";
import StatusAlert from "../components/ui/StatusAlert";
import { fadeUp, stagger } from "../components/ui/motionPresets";
import { glassCard } from "../components/ui/styles";
import { getSchemeDetail } from "../services/schemeService";
import { extractApiError } from "../utils/apiError";

const LANGUAGE_LABELS = { od: "Odia", hi: "Hindi", en: "English" };

function InfoCard({ title, children }) {
  return (
    <motion.section variants={fadeUp} className={`p-5 sm:p-6 ${glassCard}`}>
      <h2 className="text-base font-semibold tracking-tight">{title}</h2>
      <div className="mt-3 text-sm leading-relaxed text-slate-700 dark:text-slate-300">
        {children}
      </div>
    </motion.section>
  );
}

export default function SchemeDetailPage() {
  const { slug } = useParams();
  const [scheme, setScheme] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;

    const timer = setTimeout(() => {
      setLoading(true);
      setError("");

      getSchemeDetail(slug)
        .then((data) => {
          if (!cancelled) setScheme(data);
        })
        .catch((err) => {
          if (!cancelled) {
            setError(extractApiError(err, "Could not load this scheme."));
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

  if (loading) {
    return (
      <div role="status" className="space-y-4">
        <span className="sr-only">Loading scheme details...</span>
        {["h-40", "h-48", "h-48"].map((height, idx) => (
          <div
            key={`${height}-${idx}`}
            aria-hidden="true"
            className={`animate-pulse motion-reduce:animate-none ${height} ${glassCard}`}
          />
        ))}
      </div>
    );
  }

  if (error || !scheme) {
    return (
      <div className={`space-y-4 p-6 ${glassCard}`}>
        <StatusAlert type="error" message={error || "Scheme not found."} />
        <Link
          to="/schemes"
          className="inline-flex items-center rounded-xl bg-emerald-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-800"
        >
          ← Back to Schemes
        </Link>
      </div>
    );
  }

  const documentItems = scheme.required_documents
    ? scheme.required_documents
        .split(";")
        .map((item) => item.trim())
        .filter(Boolean)
    : [];

  return (
    <MotionConfig reducedMotion="user">
      <motion.div
        variants={stagger}
        initial="hidden"
        animate="show"
        className="space-y-6 text-slate-900 dark:text-slate-100"
      >
        <nav aria-label="Breadcrumb" className="flex items-center gap-2 text-sm text-slate-500 dark:text-slate-400">
          <Link to="/schemes" className="font-medium text-emerald-700 hover:underline dark:text-emerald-400">
            ← Schemes
          </Link>
          <span aria-hidden="true">/</span>
          <span className="truncate font-medium text-slate-700 dark:text-slate-200">
            {scheme.short_name || scheme.name}
          </span>
        </nav>

        <motion.header
          variants={fadeUp}
          className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-emerald-950 via-emerald-900 to-teal-800 p-6 text-white shadow-xl shadow-emerald-950/20 sm:p-8"
        >
          <div aria-hidden="true" className="pointer-events-none absolute -right-16 -top-24 h-72 w-72 rounded-full bg-amber-300/20 blur-3xl" />
          <div className="relative flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-3xl">
              <div className="flex flex-wrap gap-2">
                <span className="rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs font-medium">
                  {scheme.scheme_level === "STATE"
                    ? `State Scheme • ${scheme.state}`
                    : "Central Sector Scheme"}
                </span>
                <span className="rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs font-medium">
                  Version {scheme.version}
                </span>
                {scheme.last_verified_at && (
                  <span className="rounded-full border border-emerald-300/30 bg-emerald-400/20 px-3 py-1 text-xs font-medium text-emerald-100">
                    Verified {scheme.last_verified_at}
                  </span>
                )}
              </div>

              <h1 className="mt-4 text-2xl font-semibold tracking-tight sm:text-3xl">
                {scheme.name}
              </h1>
              {scheme.department && (
                <p className="mt-1.5 text-sm text-emerald-100/80">
                  {scheme.department}
                </p>
              )}
              <p className="mt-4 text-sm leading-relaxed text-emerald-50/95">
                {scheme.description}
              </p>
            </div>

            <div className="flex flex-wrap gap-3">
              <Link
                to={`/schemes/${scheme.slug}/eligibility`}
                className="inline-flex min-h-12 shrink-0 items-center justify-center rounded-xl bg-amber-300 px-5 py-2.5 text-sm font-semibold text-emerald-950 shadow-md transition hover:bg-amber-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-white"
              >
                Check Eligibility →
              </Link>
              {scheme.official_source_url && (
                <a
                  href={scheme.official_source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  referrerPolicy="no-referrer"
                  className="inline-flex min-h-12 shrink-0 items-center justify-center rounded-xl border border-white/25 bg-white/10 px-5 py-2.5 text-sm font-semibold text-white backdrop-blur-md transition hover:bg-white/20 focus:outline-none focus-visible:ring-2 focus-visible:ring-white"
                >
                  Open Official Portal ↗
                </a>
              )}
            </div>
          </div>
        </motion.header>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
          <div className="space-y-5">
            {scheme.benefits && (
              <InfoCard title="Key Benefits">
                <p>{scheme.benefits}</p>
              </InfoCard>
            )}

            {scheme.eligibility_criteria && (
              <InfoCard title="Eligibility Criteria Summary">
                <p>{scheme.eligibility_criteria}</p>
              </InfoCard>
            )}

            {scheme.application_process && (
              <InfoCard title="Official Application Process">
                <p>{scheme.application_process}</p>
              </InfoCard>
            )}

            {scheme.documents?.length > 0 && (
              <motion.section variants={fadeUp} className={`p-5 sm:p-6 ${glassCard}`}>
                <h2 className="text-base font-semibold tracking-tight">
                  Verified Source Documents ({scheme.documents.length})
                </h2>
                <div className="mt-4 space-y-3">
                  {scheme.documents.map((doc) => (
                    <article
                      key={doc.id}
                      className="rounded-xl border border-slate-900/10 bg-white/60 p-4 dark:border-white/10 dark:bg-slate-950/40"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <h3 className="text-sm font-semibold">{doc.title}</h3>
                        <span className="rounded-md bg-slate-900/5 px-2 py-0.5 text-xs font-medium text-slate-600 dark:bg-white/10 dark:text-slate-300">
                          {LANGUAGE_LABELS[doc.language] || doc.language}
                        </span>
                      </div>
                      {doc.extracted_text && (
                        <p className="mt-2 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
                          {doc.extracted_text}
                        </p>
                      )}
                      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500 dark:text-slate-400">
                        <span>
                          {doc.last_verified_at
                            ? `Verified ${doc.last_verified_at}`
                            : "Verification date pending"}
                        </span>
                        {doc.source_url && (
                          <a
                            href={doc.source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            referrerPolicy="no-referrer"
                            className="font-semibold text-emerald-700 hover:underline dark:text-emerald-400"
                          >
                            View Source ↗
                          </a>
                        )}
                      </div>
                    </article>
                  ))}
                </div>
              </motion.section>
            )}
          </div>

          <aside className="space-y-5">
            <motion.section variants={fadeUp} className={`p-5 sm:p-6 ${glassCard}`}>
              <h2 className="text-base font-semibold tracking-tight">
                Required Documents Checklist
              </h2>
              {documentItems.length > 0 ? (
                <ul className="mt-3 space-y-2.5 text-sm text-slate-700 dark:text-slate-300">
                  {documentItems.map((docItem) => (
                    <li key={docItem} className="flex items-start gap-2.5">
                      <span
                        aria-hidden="true"
                        className="mt-1 flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-emerald-500/20 text-[10px] font-bold text-emerald-700 dark:text-emerald-300"
                      >
                        ✓
                      </span>
                      <span>{docItem}</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-3 text-sm text-slate-500 dark:text-slate-400">
                  Document checklist not specified yet. Refer to the official portal.
                </p>
              )}
            </motion.section>

            <motion.section variants={fadeUp} className={`p-5 sm:p-6 ${glassCard}`}>
              <h2 className="text-base font-semibold tracking-tight">
                Source &amp; Provenance
              </h2>
              <dl className="mt-3 space-y-2.5 text-sm">
                <div>
                  <dt className="text-xs text-slate-500 dark:text-slate-400">Official Source</dt>
                  <dd className="mt-0.5 truncate font-medium">
                    {scheme.official_source_url ? (
                      <a
                        href={scheme.official_source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        referrerPolicy="no-referrer"
                        className="text-emerald-700 hover:underline dark:text-emerald-400"
                      >
                        {scheme.official_source_url}
                      </a>
                    ) : (
                      "Not available"
                    )}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-slate-500 dark:text-slate-400">Last Verified</dt>
                  <dd className="mt-0.5 font-medium">{scheme.last_verified_at || "Not specified"}</dd>
                </div>
                <div>
                  <dt className="text-xs text-slate-500 dark:text-slate-400">Effective Date</dt>
                  <dd className="mt-0.5 font-medium">{scheme.effective_date || "Not specified"}</dd>
                </div>
              </dl>
            </motion.section>

            <motion.div
              variants={fadeUp}
              className="rounded-2xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs leading-relaxed text-amber-900 dark:text-amber-200"
            >
              <strong>Important Notice:</strong> This summary is for farmer guidance only and does not represent official government approval. Always confirm final deadlines and submit through the official portal.
            </motion.div>
          </aside>
        </div>
      </motion.div>
    </MotionConfig>
  );
}