import { useSyncExternalStore } from "react";

const STORAGE_KEY = "km-theme";
const listeners = new Set();
const media = window.matchMedia?.("(prefers-color-scheme: dark)");

function readStored() {
  try {
    return localStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

let theme = readStored() || (media?.matches ? "dark" : "light");

function apply(next) {
  theme = next;
  document.documentElement.classList.toggle("dark", next === "dark");
  document.documentElement.style.colorScheme = next;
  listeners.forEach((listener) => listener());
}

apply(theme);

media?.addEventListener("change", (e) => {
  if (!readStored()) apply(e.matches ? "dark" : "light");
});

function subscribe(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function useTheme() {
  const current = useSyncExternalStore(subscribe, () => theme);

  function toggleTheme() {
    const next = current === "dark" ? "light" : "dark";
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {
      /* storage unavailable: the choice lasts for this visit only */
    }
    apply(next);
  }

  return { theme: current, toggleTheme };
}