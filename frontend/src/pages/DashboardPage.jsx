import { useEffect, useState } from "react";
import { MotionConfig, motion } from "framer-motion";
import { SelectField, SubmitButton, TextField } from "../components/ui/FormControls";
import StatusAlert from "../components/ui/StatusAlert";
import ThemeToggle from "../components/ui/ThemeToggle";
import { fadeUp, stagger } from "../components/ui/motionPresets";
import { glassCard } from "../components/ui/styles";
import { useAuth } from "../hooks/useAuth";
import { getFarmerProfile, updateFarmerProfile } from "../services/farmerService";
import { extractApiError } from "../utils/apiError";

const LANGUAGES = { od: "Odia", hi: "Hindi", en: "English" };

const SECTIONS = [
  { id: "personal", title: "Personal", description: "Who you are and how we should talk to you." },
  { id: "location", title: "Location", description: "Where your farm is." },
  { id: "farm", title: "Farm details", description: "Your land and what you grow." },
  { id: "eligibility", title: "Eligibility", description: "Used for scheme eligibility checks later." },
];

function StatCard({ label, value, children }) {
  return (
    <motion.div variants={fadeUp} whileHover={{ y: -3 }} className={`min-w-0 p-4 sm:p-5 ${glassCard}`}>
      <dt className="text-xs font-medium text-slate-500 dark:text-slate-400">{label}</dt>
      <dd className="mt-2 truncate text-xl font-semibold tracking-tight sm:text-2xl" title={String(value)}>
        {value}
      </dd>
      {children}
    </motion.div>
  );
}

function FormSection({ id, title, description, children }) {
  return (
    <motion.fieldset variants={fadeUp} id={id} className={`min-w-0 scroll-mt-6 p-5 sm:p-6 ${glassCard}`}>
      <legend className="sr-only">{title}</legend>
      <div aria-hidden="true" className="mb-5 border-b border-slate-900/[0.07] pb-4 dark:border-white/10">
        <h2 className="text-base font-semibold tracking-tight">{title}</h2>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{description}</p>
      </div>
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">{children}</div>
    </motion.fieldset>
  );
}

function scrollToSection(id) {
  const smooth = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const section = document.getElementById(id);
  section?.scrollIntoView({ behavior: smooth ? "smooth" : "auto", block: "start" });
  section?.querySelector("input, select")?.focus({ preventScroll: true });
}

const EMPTY_FORM = {
  full_name: "",
  preferred_language: "od",
  state: "",
  district: "",
  village: "",
  land_area_acres: "",
  land_ownership: "",
  occupation: "",
  primary_crops: "",
  is_income_tax_payer: "",
};

export default function DashboardPage() {
  const { user } = useAuth();
  const [form, setForm] = useState(EMPTY_FORM);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    let cancelled = false;

    getFarmerProfile()
      .then((data) => {
        if (cancelled) return;
        setForm({
          full_name: data.full_name || "",
          preferred_language: data.preferred_language || "od",
          state: data.state || "",
          district: data.district || "",
          village: data.village || "",
          land_area_acres: data.land_area_acres ?? "",
          land_ownership: data.land_ownership || "",
          occupation: data.occupation || "",
          primary_crops: Array.isArray(data.primary_crops)
            ? data.primary_crops.join(", ")
            : "",
          is_income_tax_payer:
            data.is_income_tax_payer === null || data.is_income_tax_payer === undefined
              ? ""
              : String(data.is_income_tax_payer),
        });
      })
      .catch((err) => {
        if (!cancelled) {
          setError(extractApiError(err, "Could not load your profile."));
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  function handleChange(e) {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSuccess("");
    setSaving(true);

    const cropsList = form.primary_crops
      .split(",")
      .map((item) => item.trim())
      .filter(Boolean);

    const payload = {
      full_name: form.full_name.trim(),
      preferred_language: form.preferred_language,
      state: form.state.trim(),
      district: form.district.trim(),
      village: form.village.trim(),
      land_area_acres: form.land_area_acres === "" ? null : form.land_area_acres,
      land_ownership: form.land_ownership,
      occupation: form.occupation.trim(),
      primary_crops: cropsList,
      is_income_tax_payer:
        form.is_income_tax_payer === "" ? null : form.is_income_tax_payer === "true",
    };

    try {
      await updateFarmerProfile(payload);
      setSuccess("Profile saved to PostgreSQL!");
    } catch (err) {
      setError(extractApiError(err, "Failed to update profile."));
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return (
      <div role="status" className="space-y-4">
        <span className="sr-only">Loading farmer profile...</span>
        {["h-28", "h-24", "h-96"].map((height) => (
          <div key={height} aria-hidden="true" className={`animate-pulse motion-reduce:animate-none ${height} ${glassCard}`} />
        ))}
      </div>
    );
  }

  // Display-only summaries of the current form values.
  const filled = Object.values(form).filter((v) => String(v).trim() !== "").length;
  const completion = Math.round((filled / Object.keys(EMPTY_FORM).length) * 100);
  const cropCount = form.primary_crops.split(",").filter((c) => c.trim()).length;
  const displayName = form.full_name || user?.email;

  return (
    <MotionConfig reducedMotion="user">
      <motion.div variants={stagger} initial="hidden" animate="show" className="space-y-4 text-slate-900 sm:space-y-6 dark:text-slate-100">
        <motion.header variants={fadeUp} className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-emerald-950 via-emerald-900 to-teal-800 p-5 text-white shadow-xl shadow-emerald-950/20 sm:p-8">
          <div aria-hidden="true" className="pointer-events-none absolute -right-16 -top-24 h-72 w-72 rounded-full bg-amber-300/25 blur-3xl" />
          <div className="relative flex items-start justify-between gap-4">
            <div className="min-w-0">
              <p className="inline-block rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs font-medium backdrop-blur-md">Farmer Dashboard</p>
              <h1 className="mt-3 break-words text-2xl font-semibold tracking-tight sm:text-3xl">Namaskar, {displayName}</h1>
              <p className="mt-2 break-words text-sm text-emerald-100/80 [overflow-wrap:anywhere]">
                Account: {user?.email} • Role: {user?.role}
              </p>
            </div>
            <ThemeToggle />
          </div>
        </motion.header>

        <motion.dl variants={stagger} className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
          <StatCard label="Profile completion" value={`${completion}%`}>
            <div aria-hidden="true" className="mt-3 h-1.5 overflow-hidden rounded-full bg-slate-200 dark:bg-white/10">
              <motion.div className="h-full rounded-full bg-gradient-to-r from-emerald-500 to-amber-400" initial={{ width: 0 }} animate={{ width: `${completion}%` }} transition={{ duration: 0.6 }} />
            </div>
          </StatCard>
          <StatCard label="Land area" value={form.land_area_acres === "" ? "—" : `${form.land_area_acres} ac`} />
          <StatCard label="Crops listed" value={cropCount} />
          <StatCard label="Language" value={LANGUAGES[form.preferred_language] || form.preferred_language} />
        </motion.dl>

        <div className="grid grid-cols-1 gap-4 sm:gap-6 lg:grid-cols-[13rem_minmax(0,1fr)]">
          <nav aria-label="Profile sections" className="hidden lg:block">
            <ul className="sticky top-6 space-y-1">
              {SECTIONS.map((s) => (
                <li key={s.id}>
                  <button type="button" onClick={() => scrollToSection(s.id)} className="w-full cursor-pointer rounded-lg px-3 py-2 text-left text-sm font-medium text-slate-600 transition hover:translate-x-1 hover:bg-slate-900/5 hover:text-slate-900 focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500 motion-reduce:transform-none dark:text-slate-400 dark:hover:bg-white/5 dark:hover:text-white">
                    {s.title}
                  </button>
                </li>
              ))}
            </ul>
          </nav>

          <section aria-labelledby="profile-heading" className="min-w-0">
            <div className="mb-4">
              <h2 id="profile-heading" className="text-lg font-semibold tracking-tight">Your Farmer Profile</h2>
              <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">Keep your farming details updated so KrishiMitra AI can check scheme eligibility later.</p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-4 sm:space-y-6">
              <FormSection {...SECTIONS[0]}>
                <TextField label="Full name" name="full_name" autoComplete="name" value={form.full_name} onChange={handleChange} placeholder="Ramesh Kumar" />
                <SelectField label="Preferred language" name="preferred_language" value={form.preferred_language} onChange={handleChange}>
                  <option value="od">Odia</option>
                  <option value="hi">Hindi</option>
                  <option value="en">English</option>
                </SelectField>
              </FormSection>

              <FormSection {...SECTIONS[1]}>
                <TextField label="State" name="state" value={form.state} onChange={handleChange} placeholder="Odisha" />
                <TextField label="District" name="district" value={form.district} onChange={handleChange} placeholder="Balasore" />
                <TextField className="sm:col-span-2" label="Village" name="village" value={form.village} onChange={handleChange} placeholder="Khantapada" />
              </FormSection>

              <FormSection {...SECTIONS[2]}>
                <TextField label="Land area (acres)" name="land_area_acres" type="number" step="0.01" inputMode="decimal" value={form.land_area_acres} onChange={handleChange} placeholder="2.50" />
                <SelectField label="Land ownership" name="land_ownership" value={form.land_ownership} onChange={handleChange}>
                  <option value="">Select ownership</option>
                  <option value="OWNER">Owner</option>
                  <option value="TENANT">Tenant</option>
                  <option value="SHARECROPPER">Sharecropper</option>
                  <option value="LANDLESS">Landless</option>
                </SelectField>
                <TextField label="Occupation" name="occupation" value={form.occupation} onChange={handleChange} placeholder="Farmer" />
                <TextField label="Primary crops" hint="Separate crops with commas." name="primary_crops" value={form.primary_crops} onChange={handleChange} placeholder="Paddy, Groundnut" />
              </FormSection>

              <FormSection {...SECTIONS[3]}>
                <SelectField label="Income tax payer?" name="is_income_tax_payer" value={form.is_income_tax_payer} onChange={handleChange}>
                  <option value="">Not specified</option>
                  <option value="false">No</option>
                  <option value="true">Yes</option>
                </SelectField>
              </FormSection>

              {/* Sticky action bar keeps Save and its result in view */}
              <div className={`sticky bottom-3 z-20 space-y-3 p-3 ${glassCard}`}>
                <StatusAlert type="error" message={error} />
                <StatusAlert type="success" message={success} />
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-end">
                  <SubmitButton busy={saving} busyLabel="Saving..." className="w-full sm:w-auto">
                    Save Profile
                  </SubmitButton>
                </div>
              </div>
            </form>
          </section>
        </div>
      </motion.div>
    </MotionConfig>
  );
}