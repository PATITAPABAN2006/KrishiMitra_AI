export function extractApiError(error, fallback = "Something went wrong.") {
  const data = error?.response?.data;
  if (!data) {
    return error?.message || fallback;
  }
  if (typeof data.detail === "string") {
    return data.detail;
  }
  if (typeof data === "object") {
    const messages = Object.entries(data).map(([field, val]) => {
      const text = Array.isArray(val) ? val.join(" ") : String(val);
      return field === "non_field_errors" ? text : `${field}: ${text}`;
    });
    if (messages.length > 0) {
      return messages.join(" | ");
    }
  }
  return fallback;
}
