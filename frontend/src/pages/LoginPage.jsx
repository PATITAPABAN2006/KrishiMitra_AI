import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { MotionConfig, motion } from "framer-motion";
import { PasswordField, SubmitButton, TextField } from "../components/ui/FormControls";
import StatusAlert from "../components/ui/StatusAlert";
import ThemeToggle from "../components/ui/ThemeToggle";
import { fadeUp, stagger } from "../components/ui/motionPresets";
// To use your own photo, put it in src/assets and import that file here instead.
import backgroundImage from "../assets/farmBackground";
import { useAuth } from "../hooks/useAuth";
import { extractApiError } from "../utils/apiError";

const PILLARS = [
  { step: "01", title: "Discover", text: "Find relevant central and state farmer schemes." },
  { step: "02", title: "Check fit", text: "Verify eligibility from your land and crop profile." },
  { step: "03", title: "Apply", text: "Follow step-by-step guidance in your own language." },
];

function Brand({ className = "" }) {
  return (
    <div className={`flex items-center gap-3 ${className}`}>
      <span aria-hidden="true" className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-600 to-teal-800 text-xs font-bold tracking-wider text-amber-100 shadow-lg shadow-emerald-900/30">
        KM
      </span>
      <div>
        <p className="text-sm font-semibold tracking-tight">KrishiMitra AI</p>
        <p className="text-xs opacity-75">Odia • Hindi • English</p>
      </div>
    </div>
  );
}

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");

    if (!email.trim() || !password) {
      setError("Please enter both email and password.");
      return;
    }

    setSubmitting(true);
    try {
      await login({ email: email.trim().toLowerCase(), password });
      navigate("/dashboard");
    } catch (err) {
      setError(extractApiError(err, "Login failed. Please check your credentials."));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <MotionConfig reducedMotion="user">
      <div className="relative isolate min-h-screen w-full overflow-hidden bg-slate-950 text-slate-900 selection:bg-emerald-300/40 lg:grid lg:grid-cols-12 dark:text-slate-100">
        {/* Full-page background picture with a slow zoom */}
        <div aria-hidden="true" className="absolute inset-0 -z-10">
          <motion.img
            src={backgroundImage}
            alt=""
            initial={{ scale: 1.1 }}
            animate={{ scale: 1 }}
            transition={{ duration: 8, ease: "easeOut" }}
            className="h-full w-full object-cover"
          />
          <div className="absolute inset-0 bg-gradient-to-r from-slate-950/65 via-slate-950/20 to-slate-950/30 transition-colors dark:bg-slate-950/35" />
        </div>

        {/* Desktop showcase */}
        <section aria-label="KrishiMitra AI overview" className="relative hidden flex-col justify-between gap-10 p-12 text-white [text-shadow:0_1px_12px_rgb(2_6_23/0.6)] lg:col-span-7 lg:flex xl:col-span-8 xl:p-16">
          <header className="relative">
            <Brand />
          </header>

          <motion.div variants={stagger} initial="hidden" animate="show" className="relative max-w-2xl space-y-6">
            <motion.p variants={fadeUp} className="inline-block rounded-full border border-white/15 bg-white/10 px-4 py-1.5 text-xs font-medium backdrop-blur-md">
              Odisha • Voice-first farmer companion
            </motion.p>
            <motion.h2 variants={fadeUp} className="text-4xl font-semibold leading-[1.1] tracking-tight xl:text-6xl">
              Government benefits,{" "}
              <span className="bg-gradient-to-r from-amber-200 to-amber-400 bg-clip-text text-transparent [text-shadow:none]">made clear and accessible.</span>
            </motion.h2>
            <motion.p variants={fadeUp} className="max-w-xl text-lg leading-relaxed text-slate-200">
              Discover government schemes, check your eligibility, and get step-by-step application assistance — all in your preferred language.
            </motion.p>
            <motion.ul variants={fadeUp} className="grid grid-cols-3 gap-3 pt-2">
              {PILLARS.map((p) => (
                <li key={p.step} className="rounded-2xl border border-white/10 bg-white/[0.07] p-4 backdrop-blur-md transition duration-300 hover:-translate-y-1 hover:border-amber-200/40 hover:bg-white/[0.12] motion-reduce:transform-none">
                  <p className="text-xs font-semibold text-amber-300">{p.step}</p>
                  <p className="mt-2 text-sm font-semibold">{p.title}</p>
                  <p className="mt-1 text-xs leading-relaxed text-slate-300">{p.text}</p>
                </li>
              ))}
            </motion.ul>
          </motion.div>

          <footer className="relative border-t border-white/20 pt-5 text-xs text-slate-100">
            Simplifying scheme access for every farmer
          </footer>
        </section>

        <main className="relative flex min-h-screen flex-col px-4 py-5 sm:px-8 lg:col-span-5 xl:col-span-4">
          <div className="relative flex items-center justify-between gap-3">
            <Brand className="text-white drop-shadow-md lg:invisible" />
            <ThemeToggle />
          </div>

          <div className="relative flex flex-1 items-center justify-center py-8">
            <motion.div variants={stagger} initial="hidden" animate="show" className="w-full max-w-md rounded-3xl border border-white/40 bg-white/85 p-6 shadow-2xl shadow-slate-950/40 backdrop-blur-xl sm:p-8 dark:border-white/10 dark:bg-slate-950/75">
              <motion.div variants={fadeUp} className="mb-6">
                <p className="text-sm font-medium text-emerald-700 dark:text-emerald-400">Farmer portal</p>
                <h1 className="mt-1 text-2xl font-semibold tracking-tight sm:text-3xl">Farmer Login</h1>
                <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
                  Sign in to access your farm profile, check scheme eligibility, and continue your application guidance.
                </p>
              </motion.div>

              <StatusAlert type="error" message={error} className="mb-5" />

              <motion.form variants={fadeUp} onSubmit={handleSubmit} className="space-y-5">
                <TextField id="login-email" label="Email" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="farmer@example.com" required />
                <PasswordField id="login-password" label="Password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Enter your password" required />
                <SubmitButton busy={submitting} busyLabel="Signing in..." className="w-full">
                  Login
                </SubmitButton>
              </motion.form>

              <motion.p variants={fadeUp} className="mt-6 border-t border-slate-900/10 pt-5 text-center text-sm text-slate-600 dark:border-white/10 dark:text-slate-400">
                New farmer?{" "}
                <Link to="/register" className="rounded font-semibold text-emerald-700 underline-offset-4 hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500 dark:text-emerald-400">
                  Create an account
                </Link>
              </motion.p>
            </motion.div>
          </div>
        </main>
      </div>
    </MotionConfig>
  );
}