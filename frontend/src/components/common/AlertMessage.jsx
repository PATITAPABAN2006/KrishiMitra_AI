export default function AlertMessage({ type = "error", message }) {
  if (!message) return null;

  const styles =
    type === "success"
      ? "bg-emerald-50 border-emerald-300 text-emerald-800"
      : "bg-red-50 border-red-300 text-red-800";

  return (
    <div
      role="alert"
      className={`border rounded-lg px-4 py-3 text-sm mb-4 ${styles}`}
    >
      {message}
    </div>
  );
}