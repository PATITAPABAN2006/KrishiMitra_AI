import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { fetchPublicQuickFill } from "../services/applicationService";

export default function QuickFillPage() {
  const { token } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [copiedKey, setCopiedKey] = useState("");

  useEffect(() => {
    // Prevent search engines from indexing ephemeral Quick-Fill sheets.
    const meta = document.createElement("meta");
    meta.name = "robots";
    meta.content = "noindex, nofollow";
    document.head.appendChild(meta);
    return () => {
      meta.remove();
    };
  }, []);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const res = await fetchPublicQuickFill(token);
        if (active) setData(res);
      } catch (err) {
        if (active) {
          setError(
            err?.response?.data?.detail ||
              "This Quick-Fill link is invalid, expired, or has been revoked."
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [token]);

  async function handleCopy(key, value) {
    try {
      await navigator.clipboard.writeText(value);
      setCopiedKey(key);
      setTimeout(() => setCopiedKey(""), 1600);
    } catch {
      setCopiedKey("");
    }
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-2xl rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300">
        Loading Quick-Fill Sheet...
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="mx-auto max-w-xl rounded-2xl border border-rose-300 bg-rose-50 p-6 text-center dark:border-rose-900 dark:bg-rose-950/40">
        <h1 className="text-lg font-bold text-rose-900 dark:text-rose-200">
          Quick-Fill Link Unavailable
        </h1>
        <p className="mt-2 text-sm text-rose-800 dark:text-rose-300">{error}</p>
        <p className="mt-3 text-xs text-slate-600 dark:text-slate-400">
          Ask the farmer to export a fresh Ready-to-Apply PDF or generate a new 24-hour link in KrishiMitra AI.
        </p>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div className="rounded-2xl border border-emerald-200 bg-emerald-950 p-5 text-white shadow-md">
        <p className="text-[11px] font-semibold uppercase tracking-wider text-emerald-300">
          CSC / Cafe Operator • 1-Tap Copy Sheet (Zero-PII)
        </p>
        <h1 className="mt-1 text-xl font-bold">{data.template_title}</h1>
        <p className="mt-1 text-xs text-emerald-100/85">
          {data.scheme_name} • Expires {String(data.expires_at).slice(0, 19).replace("T", " ")} UTC
        </p>
        {data.official_portal_url && (
          <a
            href={data.official_portal_url}
            target="_blank"
            rel="noopener noreferrer"
            referrerPolicy="no-referrer"
            className="mt-3 inline-block rounded-lg bg-emerald-400 px-3 py-1.5 text-xs font-semibold text-emerald-950 hover:bg-emerald-300"
          >
            Open Official Portal ↗
          </a>
        )}
      </div>

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <h2 className="text-base font-bold text-slate-900 dark:text-white">
          Copy-Ready Non-PII Fields
        </h2>
        <div className="mt-3 space-y-2.5">
          {data.copy_fields?.length === 0 ? (
            <p className="text-sm text-slate-500">No fields filled yet.</p>
          ) : (
            data.copy_fields.map((field) => (
              <div
                key={field.key}
                className="flex items-center justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 dark:border-slate-700 dark:bg-slate-800/60"
              >
                <div className="min-w-0">
                  <p className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
                    {field.label}
                  </p>
                  <p className="truncate text-sm font-semibold text-slate-900 dark:text-white">
                    {field.value}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => handleCopy(field.key, field.value)}
                  className="shrink-0 cursor-pointer rounded-lg border border-emerald-600 px-3 py-1.5 text-xs font-semibold text-emerald-700 hover:bg-emerald-50 dark:border-emerald-400 dark:text-emerald-300 dark:hover:bg-emerald-950/50"
                >
                  {copiedKey === field.key ? "Copied!" : "Copy"}
                </button>
              </div>
            ))
          )}
        </div>
      </section>

      {data.documents_to_carry?.length > 0 && (
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <h2 className="text-base font-bold text-slate-900 dark:text-white">
            Originals Farmer Should Carry Physically
          </h2>
          <ul className="mt-3 space-y-1.5 text-sm text-slate-700 dark:text-slate-300">
            {data.documents_to_carry.map((doc) => (
              <li key={doc.name} className="flex items-center gap-2">
                <span className={doc.ready ? "text-emerald-600 font-bold" : "text-amber-600 font-bold"}>
                  {doc.ready ? "✓" : "•"}
                </span>
                <span>{doc.name}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <p className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900 dark:border-amber-700/60 dark:bg-amber-950/30 dark:text-amber-200">
        {data.disclaimer}
      </p>
    </div>
  );
}