import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../../hooks/useAuth";
import ThemeToggle from "../ui/ThemeToggle";

const navLinkClass = ({ isActive }) =>
  `rounded-lg px-3 py-2 text-sm font-medium transition focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-300 ${
    isActive
      ? "bg-white/20 text-white shadow-inner"
      : "text-emerald-100/85 hover:bg-white/10 hover:text-white"
  }`;

export default function Layout({ children }) {
  const { user, isAuthenticated, logout } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);

  function handleLogout() {
    setMenuOpen(false);
    logout();
    navigate("/login");
  }

  return (
    <div className="flex min-h-screen flex-col bg-stone-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <header className="sticky top-0 z-30 border-b border-emerald-800/40 bg-emerald-950/95 text-white shadow-md backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <Link
            to="/"
            onClick={() => setMenuOpen(false)}
            className="flex items-center gap-2.5 text-lg font-bold tracking-tight focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-300 sm:text-xl"
          >
            <span
              aria-hidden="true"
              className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-emerald-400 to-amber-300 text-sm font-extrabold text-emerald-950 shadow-sm"
            >
              KM
            </span>
            <span>KrishiMitra AI</span>
          </Link>

          <nav aria-label="Primary navigation" className="hidden items-center gap-2 md:flex">
            {isAuthenticated ? (
              <>
                <NavLink to="/dashboard" className={navLinkClass}>
                  Dashboard
                </NavLink>
                <NavLink to="/schemes" className={navLinkClass}>
                  Schemes
                </NavLink>
                <NavLink to="/voice" className={navLinkClass}>
                  Voice Assistant
                </NavLink>
                <NavLink to="/applications" className={navLinkClass}>
                  Applications
                </NavLink>
                <span className="ml-2 max-w-48 truncate rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs text-emerald-100">
                  {user?.email}
                </span>
                <ThemeToggle />
                <button
                  type="button"
                  onClick={handleLogout}
                  className="ml-1 cursor-pointer rounded-lg bg-white/15 px-3.5 py-2 text-sm font-medium text-white transition hover:bg-white/25 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-300"
                >
                  Logout
                </button>
              </>
            ) : (
              <>
                <NavLink to="/login" className={navLinkClass}>
                  Login
                </NavLink>
                <Link
                  to="/register"
                  className="rounded-lg bg-white px-3.5 py-2 text-sm font-semibold text-emerald-950 shadow-sm transition hover:bg-emerald-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-300"
                >
                  Register
                </Link>
                <ThemeToggle />
              </>
            )}
          </nav>

          <div className="flex items-center gap-2 md:hidden">
            <ThemeToggle />
            <button
              type="button"
              onClick={() => setMenuOpen((prev) => !prev)}
              aria-expanded={menuOpen}
              aria-label={menuOpen ? "Close navigation menu" : "Open navigation menu"}
              className="inline-flex h-10 w-10 cursor-pointer items-center justify-center rounded-lg border border-white/15 bg-white/10 text-white hover:bg-white/20 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-300"
            >
              <svg aria-hidden="true" viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2">
                {menuOpen ? (
                  <path strokeLinecap="round" d="M6 6l12 12M18 6L6 18" />
                ) : (
                  <path strokeLinecap="round" d="M4 7h16M4 12h16M4 17h16" />
                )}
              </svg>
            </button>
          </div>
        </div>

        {menuOpen && (
          <div className="border-t border-white/10 bg-emerald-950 px-4 py-3 md:hidden">
            <div className="flex flex-col gap-2">
              {isAuthenticated ? (
                <>
                  <p className="truncate px-3 py-1 text-xs text-emerald-200/80">
                    Signed in as {user?.email}
                  </p>
                  <NavLink
                    to="/dashboard"
                    onClick={() => setMenuOpen(false)}
                    className={navLinkClass}
                  >
                    Dashboard
                  </NavLink>
                  <NavLink
                    to="/schemes"
                    onClick={() => setMenuOpen(false)}
                    className={navLinkClass}
                  >
                    Schemes
                  </NavLink>
                  <NavLink
                    to="/voice"
                    onClick={() => setMenuOpen(false)}
                    className={navLinkClass}
                  >
                    Voice Assistant
                  </NavLink>
                  <NavLink
                    to="/applications"
                    onClick={() => setMenuOpen(false)}
                    className={navLinkClass}
                  >
                    Applications
                  </NavLink>
                  <button
                    type="button"
                    onClick={handleLogout}
                    className="mt-1 cursor-pointer rounded-lg bg-white/15 px-3 py-2 text-left text-sm font-medium text-white hover:bg-white/25"
                  >
                    Logout
                  </button>
                </>
              ) : (
                <>
                  <NavLink
                    to="/login"
                    onClick={() => setMenuOpen(false)}
                    className={navLinkClass}
                  >
                    Login
                  </NavLink>
                  <NavLink
                    to="/register"
                    onClick={() => setMenuOpen(false)}
                    className={navLinkClass}
                  >
                    Register
                  </NavLink>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6 sm:py-8">
        {children}
      </main>
    </div>
  );
}