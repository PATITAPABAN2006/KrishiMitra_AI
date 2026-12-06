import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { MotionConfig, motion } from "framer-motion";
import StatusAlert from "../components/ui/StatusAlert";
import { fadeUp, stagger } from "../components/ui/motionPresets";
import { glassCard } from "../components/ui/styles";
import { getSchemes } from "../services/schemeService";
import { extractApiError } from "../utils/apiError";

const LEVEL_FILTERS = [
  { value: "", label: "All Schemes" },
  { value: "CENTRAL", label: "Central" },
  { value: "STATE", label: "State" },
];

export default function SchemesPage() {
  const [schemes, setSchemes] = useState([]);
  const [search, setSearch] = useState("");
  const [level, setLevel] = useState("");
  const [stateFilter, setStateFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;

    const timer = setTimeout(() => {
      setLoading(true);
      setError("");

      const params = {};
      if (search.trim()) params.search = search.trim();
      if (level) params.level = level;
      if (stateFilter) params.state = stateFilter;

      getSchemes(params)
        .then((data) => {
          if (!cancelled) {
            setSchemes(Array.isArray(data) ? data : []);
          }
        })
        .catch((err) => {
          if (!cancelled) {
            setError(extractApiError(err, "Failed to load verified schemes."));
          }
        })
        .finally(() => {
          if (!cancelled) {
            setLoading(false);
          }
        });
    }, search ? 250 : 0);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [search, level, stateFilter]);

  function clearFilters() {
    setSearch("");
    setLevel("");
    setStateFilter("");
  }

  const hasActiveFilters = Boolean(search.trim() || level || stateFilter);

  return (
    <MotionConfig reducedMotion="user">
      <motion.div
        variants={stagger}
        initial="hidden"
        animate="show"
        className="space-y-6 text-slate-900 dark:text-slate-100"
      >
        <motion.header
          variants={fadeUp}
          className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-emerald-950 via-emerald-900 to-teal-800 p-6 text-white shadow-xl shadow-emerald-950/20 sm:p-8"
        >
          <div aria-hidden="true" className="pointer-events-none absolute -right-16 -top-20 h-64 w-64 rounded-full bg-amber-300/20 blur-3xl" />
          <div className="relative flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="inline-block rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs font-medium backdrop-blur-md">
                Verified Knowledge Base
              </p>
              <h1 className="mt-3 text-2xl font-semibold tracking-tight sm:text-3xl">
                Government Schemes for Farmers
              </h1>
              <p className="mt-2 max-w-2xl text-sm text-emerald-100/85">
                Explore Central and Odisha schemes curated from official government portals with source links and verification dates.
              </p>
            </div>
            <div className="shrink-0 rounded-xl border border-white/15 bg-white/10 px-4 py-2.5 text-sm font-medium backdrop-blur-md">
              {loading ? "Searching..." : `${schemes.length} ${schemes.length === 1 ? "scheme" : "schemes"} found`}
            </div>
          </div>
        </motion.header>

        <motion.section
          variants={fadeUp}
          aria-label="Search and filter schemes"
          className={`space-y-4 p-4 sm:p-5 ${glassCard}`}
        >
          <div className="grid grid-cols-1 gap-3 md:grid-cols-[minmax(0,1fr)_13rem]">
            <div className="relative">
              <label htmlFor="scheme-search" className="sr-only">
                Search schemes
              </label>
              <svg
                aria-hidden="true"
                viewBox="0 0 24 24"
                className="pointer-events-none absolute left-3.5 top-1/2 h-5 w-5 -translate-y-1/2 text-slate-400"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
              >
                <circle cx="11" cy="11" r="7" />
                <path strokeLinecap="round" d="m20 20-3.5-3.5" />
              </svg>
              <input
                id="scheme-search"
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search by scheme, benefit, crop, or Odisha..."
                className="block min-h-12 w-full rounded-xl border border-slate-300 bg-white/90 pl-11 pr-4 text-sm text-slate-900 shadow-sm transition placeholder:text-slate-400 focus:border-emerald-600 focus:outline-none focus:ring-4 focus:ring-emerald-500/20 dark:border-white/10 dark:bg-slate-950/60 dark:text-slate-100 dark:placeholder:text-slate-500"
              />
            </div>

            <div>
              <label htmlFor="state-filter" className="sr-only">
                Filter by state
              </label>
              <select
                id="state-filter"
                value={stateFilter}
                onChange={(e) => setStateFilter(e.target.value)}
                className="block min-h-12 w-full cursor-pointer rounded-xl border border-slate-300 bg-white/90 px-3.5 text-sm text-slate-900 shadow-sm focus:border-emerald-600 focus:outline-none focus:ring-4 focus:ring-emerald-500/20 dark:border-white/10 dark:bg-slate-950/60 dark:text-slate-100"
              >
                <option value="">All States / India</option>
                <option value="Odisha">Odisha</option>
              </select>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-2" role="group" aria-label="Scheme level filter">
              {LEVEL_FILTERS.map((item) => {
                const active = level === item.value;
                return (
                  <button
                    key={item.label}
                    type="button"
                    onClick={() => setLevel(item.value)}
                    aria-pressed={active}
                    className={`cursor-pointer rounded-lg px-3.5 py-2 text-xs font-semibold transition focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500 ${
                      active
                        ? "bg-emerald-700 text-white shadow-sm"
                        : "border border-slate-300 bg-white/70 text-slate-700 hover:bg-slate-100 dark:border-white/10 dark:bg-white/5 dark:text-slate-300 dark:hover:bg-white/10"
                    }`}
                  >
                    {item.label}
                  </button>
                );
              })}
            </div>

            {hasActiveFilters && (
              <button
                type="button"
                onClick={clearFilters}
                className="cursor-pointer text-xs font-semibold text-emerald-700 hover:underline dark:text-emerald-400"
              >
                Clear filters
              </button>
            )}
          </div>
        </motion.section>

        <StatusAlert type="error" message={error} />

        {loading ? (
          <div role="status" className="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
            <span className="sr-only">Loading schemes...</span>
            {[1, 2, 3].map((item) => (
              <div
                key={item}
                aria-hidden="true"
                className={`h-72 animate-pulse motion-reduce:animate-none ${glassCard}`}
              />
            ))}
          </div>
        ) : schemes.length === 0 ? (
          <div className={`p-8 text-center ${glassCard}`}>
            <h2 className="text-lg font-semibold">No matching schemes found</h2>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
              Try clearing your search or switching the level/state filter.
            </p>
            {hasActiveFilters && (
              <button
                type="button"
                onClick={clearFilters}
                className="mt-4 cursor-pointer rounded-xl bg-emerald-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-800"
              >
                Reset filters
              </button>
            )}
          </div>
        ) : (
          <motion.div
            variants={stagger}
            className="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3"
          >
            {schemes.map((scheme) => (
              <motion.article
                key={scheme.id}
                variants={fadeUp}
                whileHover={{ y: -4 }}
                className={`flex flex-col justify-between p-5 ${glassCard}`}
              >
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span
                      className={`rounded-md px-2.5 py-1 text-xs font-semibold ${
                        scheme.scheme_level === "STATE"
                          ? "bg-amber-500/15 text-amber-800 dark:text-amber-200"
                          : "bg-emerald-500/15 text-emerald-800 dark:text-emerald-200"
                      }`}
                    >
                      {scheme.scheme_level === "STATE"
                        ? `State • ${scheme.state || "Regional"}`
                        : "Central Govt"}
                    </span>
                    {scheme.last_verified_at && (
                      <span className="text-xs text-slate-500 dark:text-slate-400">
                        Verified {scheme.last_verified_at}
                      </span>
                    )}
                  </div>

                  <h2 className="mt-3 text-lg font-semibold leading-snug">
                    {scheme.short_name || scheme.name}
                  </h2>
                  {scheme.short_name && scheme.name !== scheme.short_name && (
                    <p className="mt-0.5 text-xs font-medium text-slate-500 dark:text-slate-400">
                      {scheme.name}
                    </p>
                  )}

                  <p className="mt-3 line-clamp-3 text-sm text-slate-600 dark:text-slate-300">
                    {scheme.description}
                  </p>

                  {scheme.benefits && (
                    <div className="mt-4 rounded-xl border border-emerald-500/20 bg-emerald-500/10 p-3">
                      <p className="text-xs font-semibold uppercase tracking-wider text-emerald-800 dark:text-emerald-300">
                        Key Benefit
                      </p>
                      <p className="mt-1 line-clamp-3 text-xs leading-relaxed text-slate-700 dark:text-slate-200">
                        {scheme.benefits}
                      </p>
                    </div>
                  )}
                </div>

                <div className="mt-5 flex items-center justify-between gap-3 border-t border-slate-900/10 pt-4 dark:border-white/10">
                  <Link
                    to={`/schemes/${scheme.slug}`}
                    className="inline-flex items-center text-sm font-semibold text-emerald-700 hover:underline dark:text-emerald-400"
                  >
                    View Details →
                  </Link>
                  {scheme.official_source_url && (
                    <a
                      href={scheme.official_source_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs font-medium text-slate-500 hover:text-slate-800 hover:underline dark:text-slate-400 dark:hover:text-white"
                    >
                      Official Portal ↗
                    </a>
                  )}
                </div>
              </motion.article>
            ))}
          </motion.div>
        )}
      </motion.div>
    </MotionConfig>
  );
}