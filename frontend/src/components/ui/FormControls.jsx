import { useId, useState } from "react";
import { motion } from "framer-motion";

const controlClass =
  "block w-full min-h-12 scroll-mb-28 rounded-xl border border-slate-300 bg-white/90 px-3.5 py-2.5 text-base text-slate-900 shadow-sm transition placeholder:text-slate-400 hover:border-slate-400 focus:border-emerald-600 focus:outline-none focus:ring-4 focus:ring-emerald-500/20 sm:text-sm dark:border-white/10 dark:bg-slate-950/60 dark:text-slate-100 dark:placeholder:text-slate-500 dark:hover:border-white/25 dark:focus:border-emerald-400";

function Field({ id, label, hint, optional, className = "", children }) {
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-1.5 flex items-baseline justify-between gap-2 text-sm font-medium text-slate-700 dark:text-slate-200">
        <span>{label}</span>
        {optional && <span className="text-xs font-normal text-slate-500 dark:text-slate-400">Optional</span>}
      </label>
      {children}
      {hint && (
        <p id={`${id}-hint`} className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">
          {hint}
        </p>
      )}
    </div>
  );
}

export function TextField({ id, label, hint, optional, className, ...props }) {
  const autoId = useId();
  const fieldId = id || autoId;
  return (
    <Field id={fieldId} label={label} hint={hint} optional={optional} className={className}>
      <input id={fieldId} aria-describedby={hint ? `${fieldId}-hint` : undefined} className={controlClass} {...props} />
    </Field>
  );
}

export function SelectField({ id, label, hint, className, children, ...props }) {
  const autoId = useId();
  const fieldId = id || autoId;
  return (
    <Field id={fieldId} label={label} hint={hint} className={className}>
      <div className="relative">
        <select id={fieldId} aria-describedby={hint ? `${fieldId}-hint` : undefined} className={`${controlClass} cursor-pointer appearance-none pr-10`} {...props}>
          {children}
        </select>
        <svg aria-hidden="true" viewBox="0 0 20 20" className="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" fill="none" stroke="currentColor" strokeWidth="1.8">
          <path d="m5 7.5 5 5 5-5" />
        </svg>
      </div>
    </Field>
  );
}

export function PasswordField({ id, label, hint, className, ...props }) {
  const autoId = useId();
  const fieldId = id || autoId;
  const [visible, setVisible] = useState(false);
  return (
    <Field id={fieldId} label={label} hint={hint} className={className}>
      <div className="relative">
        <input id={fieldId} type={visible ? "text" : "password"} aria-describedby={hint ? `${fieldId}-hint` : undefined} className={`${controlClass} pr-20`} {...props} />
        <button
          type="button"
          onClick={() => setVisible((prev) => !prev)}
          aria-controls={fieldId}
          aria-label={visible ? "Hide password" : "Reveal password"}
          className="absolute right-1.5 top-1/2 min-h-9 -translate-y-1/2 cursor-pointer rounded-lg px-3 text-xs font-semibold text-emerald-800 transition-colors hover:bg-emerald-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500 dark:text-emerald-300 dark:hover:bg-white/10"
        >
          {visible ? "Hide" : "Show"}
        </button>
      </div>
    </Field>
  );
}

export function SubmitButton({ busy, busyLabel, children, className = "" }) {
  return (
    <motion.button
      type="submit"
      disabled={busy}
      aria-busy={busy}
      whileHover={busy ? undefined : { y: -2 }}
      whileTap={busy ? undefined : { scale: 0.98 }}
      className={`inline-flex min-h-12 cursor-pointer items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-emerald-700 to-teal-700 px-6 text-sm font-semibold text-white shadow-lg shadow-emerald-700/25 transition-[filter,box-shadow] hover:shadow-xl hover:shadow-emerald-700/30 hover:brightness-110 focus:outline-none focus-visible:ring-4 focus-visible:ring-emerald-500/40 disabled:cursor-not-allowed disabled:opacity-60 ${className}`}
    >
      {busy && <span aria-hidden="true" className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white motion-reduce:animate-none" />}
      {busy ? busyLabel : children}
    </motion.button>
  );
}