import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../../hooks/useAuth";

export default function Layout({ children }) {
  const { user, isAuthenticated, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login");
  }

  return (
    <div className="min-h-screen bg-stone-50 dark:bg-slate-950 flex flex-col">
      <header className="bg-emerald-800 dark:bg-emerald-950 text-white shadow-sm">
        <div className="max-w-5xl mx-auto px-4 py-3 flex items-center justify-between">
          <Link to="/" className="text-xl font-bold tracking-tight">
            KrishiMitra AI
          </Link>
          <nav className="flex items-center gap-4 text-sm font-medium">
            {isAuthenticated ? (
              <>
                <span className="hidden sm:inline text-emerald-100">
                  {user?.email}
                </span>
                <Link to="/dashboard" className="hover:underline">
                  Dashboard
                </Link>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="bg-white/15 hover:bg-white/25 px-3 py-1.5 rounded-md cursor-pointer"
                >
                  Logout
                </button>
              </>
            ) : (
              <>
                <Link to="/login" className="hover:underline">
                  Login
                </Link>
                <Link
                  to="/register"
                  className="bg-white text-emerald-900 px-3 py-1.5 rounded-md font-semibold hover:bg-emerald-50"
                >
                  Register
                </Link>
              </>
            )}
          </nav>
        </div>
      </header>

      <main className="flex-1 max-w-5xl w-full mx-auto px-4 py-8">
        {children}
      </main>
    </div>
  );
}