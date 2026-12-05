import { useEffect, useState } from "react";
import { TOKEN_KEYS } from "../services/api";
import {
  clearTokens,
  fetchCurrentUser,
  loginUser,
  registerFarmer,
  saveTokens,
} from "../services/authService";
import { AuthContext } from "./authContext";

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(() =>
    Boolean(localStorage.getItem(TOKEN_KEYS.ACCESS))
  );

  useEffect(() => {
    const token = localStorage.getItem(TOKEN_KEYS.ACCESS);
    if (!token) {
      return;
    }

    let cancelled = false;
    fetchCurrentUser()
      .then((userData) => {
        if (!cancelled) {
          setUser(userData);
        }
      })
      .catch(() => {
        clearTokens();
        if (!cancelled) {
          setUser(null);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    const handleForcedLogout = () => setUser(null);
    window.addEventListener("auth:logout", handleForcedLogout);
    return () => window.removeEventListener("auth:logout", handleForcedLogout);
  }, []);

  async function login(payload) {
    const tokens = await loginUser(payload);
    saveTokens(tokens);
    const userData = await fetchCurrentUser();
    setUser(userData);
    return userData;
  }

  async function register(payload) {
    const data = await registerFarmer(payload);
    saveTokens(data.tokens);
    setUser(data.user);
    return data.user;
  }

  function logout() {
    clearTokens();
    setUser(null);
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: Boolean(user),
        loading,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}