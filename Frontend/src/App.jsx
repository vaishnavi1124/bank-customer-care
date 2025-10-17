// bank-care-frontend/src/App.jsx
import React, { useEffect, useState } from "react";
import { BrowserRouter as Router, Routes, Route, Navigate } from "react-router-dom";
import Chatbot from "./components/Chatbot/Chatbot";
import Login from "./components/Login";
import ProtectedRoute from "./components/ProtectedRoute";
import { getAuth, setAuth, clearAuth } from "./utils/auth";
import { ToastContainer, toast } from "react-toastify";         // ✅ Toast
import "react-toastify/dist/ReactToastify.css";                  // ✅ Toast CSS

export default function App() {
  const [auth, setAuthState] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  const RAW_API_URL = import.meta.env.VITE_API_URL || "";
  const API_URL = RAW_API_URL.replace(/\/+$/, ""); // normalize trailing slash

  useEffect(() => {
    const timer = setTimeout(() => {
      const stored = getAuth();
      if (stored) setAuthState(stored);
      setIsLoading(false);
    }, 500);
    return () => clearTimeout(timer);
  }, []);

  const handleLogin = (token, user) => {
    setAuth(token, user);
    setAuthState({ token, user });

    toast.success("✅ Logged in successfully", {
      position: "top-right",
      autoClose: 1200,
      theme: "colored",
    });

    setTimeout(() => {
      window.location.href = "/chat";
    }, 1250);
  };

  const handleLogout = async () => {
    try {
      const stored = getAuth();
      const token = stored?.token;

      // Best-effort server-side revoke (still logout locally even if this fails)
      if (token) {
        try {
          await fetch(`${API_URL}/api/logout`, {
            method: "POST",
            headers: {
              Authorization: `Bearer ${token}`,
              Accept: "application/json",
            },
          });
        } catch {
          // ignore network/CORS errors and proceed to clear local session
        }
      }

      toast.success("✅ Successfully logged out", {
        position: "top-right",
        autoClose: 1500,
        theme: "colored",
      });

      setTimeout(() => {
        clearAuth();
        setAuthState(null);
        window.location.href = "/login";
      }, 1600);
    } catch {
      // Fallback: force clear & redirect
      clearAuth();
      setAuthState(null);
      window.location.href = "/login";
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen w-full flex items-center justify-center text-white bg-slate-800">
        Loading session...
      </div>
    );
  }

  return (
    <Router>
      <Routes>
        <Route path="/login" element={<Login onLogin={handleLogin} />} />
        <Route
          path="/chat"
          element={
            <ProtectedRoute>
              <Chatbot user={auth?.user} onLogout={handleLogout} />
            </ProtectedRoute>
          }
        />
        <Route
          path="/"
          element={<Navigate to={auth ? "/chat" : "/login"} replace />}
        />
      </Routes>

      {/* ✅ Toast container mounted once at app root */}
      <ToastContainer />
    </Router>
  );
}
