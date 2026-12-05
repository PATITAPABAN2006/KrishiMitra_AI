import { motion } from "framer-motion";

const TONES = {
  error: "border-red-300 bg-red-50 text-red-800 dark:border-red-400/30 dark:bg-red-950 dark:text-red-200",
  success: "border-emerald-300 bg-emerald-50 text-emerald-900 dark:border-emerald-400/30 dark:bg-emerald-950 dark:text-emerald-200",
};

export default function StatusAlert({ type = "error", message, className = "" }) {
  if (!message) return null;
  return (
    <motion.div
      role={type === "error" ? "alert" : "status"}
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      className={`rounded-xl border px-4 py-3 text-sm font-medium ${TONES[type]} ${className}`}
    >
      {message}
    </motion.div>
  );
}