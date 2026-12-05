import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { MotionConfig, motion } from "framer-motion";
import { PasswordField, SelectField, SubmitButton, TextField } from "../components/ui/FormControls";
import StatusAlert from "../components/ui/StatusAlert";
import ThemeToggle from "../components/ui/ThemeToggle";
import { fadeUp, stagger } from "../components/ui/motionPresets";
import { glassCard } from "../components/ui/styles";
import { useAuth } from "../hooks/useAuth";
import { extractApiError } from "../utils/apiError";

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [preferredLanguage, setPreferredLanguage] = useState("od");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");

    if (!email.trim()) {
      setError("Email is required.");
      return;
    }
    if (password.length < 8) {
      setError("Password must be at least 8 characters long.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setSubmitting(true);
    try {
      await register({
        email: email.trim().toLowerCase(),
        phone_number: phoneNumber.trim(),
        preferred_language: preferredLanguage,
        password,
      });
      navigate("/dashboard");
    } catch (err) {
      setError(extractApiError(err, "Registration failed. Please check your details."));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <MotionConfig reducedMotion="user">
      <div className="relative isolate mx-auto w-full max-w-xl py-4 sm:py-8">
        <div aria-hidden="true" className="pointer-events-none absolute inset-0 -z-10">
          <div className="absolute right-0 top-0 h-64 w-64 rounded-full bg-amber-300/30 blur-3xl dark:bg-amber-500/10" />
          <div className="absolute bottom-0 left-0 h-64 w-64 rounded-full bg-emerald-300/30 blur-3xl dark:bg-emerald-500/15" />
        </div>

        <motion.div variants={stagger} initial="hidden" animate="show" className={`p-5 text-slate-900 sm:p-8 dark:text-slate-100 ${glassCard}`}>
          <motion.div variants={fadeUp} className="mb-6 flex items-start justify-between gap-4">
            <div>
              <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">Create Farmer Account</h1>
              <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">Register to discover schemes and manage your profile.</p>
            </div>
            <ThemeToggle />
          </motion.div>

          <StatusAlert type="error" message={error} className="mb-5" />

          <motion.form variants={fadeUp} onSubmit={handleSubmit} className="grid grid-cols-1 gap-5 sm:grid-cols-2">
            <TextField className="sm:col-span-2" id="reg-email" label="Email *" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="farmer@example.com" required />
            <TextField id="reg-phone" label="Phone number" optional type="tel" autoComplete="tel" value={phoneNumber} onChange={(e) => setPhoneNumber(e.target.value)} placeholder="9876543210" />
            <SelectField id="reg-lang" label="Preferred language" value={preferredLanguage} onChange={(e) => setPreferredLanguage(e.target.value)}>
              <option value="od">Odia</option>
              <option value="hi">Hindi</option>
              <option value="en">English</option>
            </SelectField>
            <PasswordField className="sm:col-span-2" id="reg-password" label="Password *" hint="Use at least 8 characters." autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="At least 8 characters" required />
            <PasswordField className="sm:col-span-2" id="reg-confirm" label="Confirm password *" autoComplete="new-password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} placeholder="Re-enter password" required />
            <SubmitButton busy={submitting} busyLabel="Creating account..." className="w-full sm:col-span-2">
              Register
            </SubmitButton>
          </motion.form>

          <motion.p variants={fadeUp} className="mt-6 border-t border-slate-900/10 pt-5 text-center text-sm text-slate-600 dark:border-white/10 dark:text-slate-400">
            Already registered?{" "}
            <Link to="/login" className="rounded font-semibold text-emerald-700 underline-offset-4 hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500 dark:text-emerald-400">
              Login
            </Link>
          </motion.p>
        </motion.div>
      </div>
    </MotionConfig>
  );
}