// Customer-Care-Frontend\src\components\Chatbot\ChatHeader.jsx
import React, { useState } from "react";
import { FaSignOutAlt, FaUserCircle, FaShieldAlt, FaWifi } from "react-icons/fa";
import { RiBankFill } from "react-icons/ri";
import { getAuth, clearAuth } from "../../utils/auth";
import { toast } from "react-toastify";

export default function ChatHeader({ user, onLogout }) {
  const [isSigningOut, setIsSigningOut] = useState(false);
  const [isOnline] = useState(true); // Add this state for online status

  const safeUser = user || {};
  const bankLabel = safeUser.bankName || safeUser.bank_name || "Bank";
  const firstName =
    (safeUser.name && String(safeUser.name).split(" ")[0]) ||
    safeUser.username ||
    "User";

  const RAW_API_URL = import.meta.env.VITE_API_URL || "";
  const API_URL = RAW_API_URL.replace(/\/+$/, "");

  const handleLogout = async () => {
    if (isSigningOut) return;
    setIsSigningOut(true);

    try {
      if (onLogout) {
        await onLogout();
        return;
      }

      const auth = getAuth();
      const token = auth?.token;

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
          // Ignore network errors
        }
      }

      toast.success("✅ Successfully logged out", {
        position: "top-right",
        autoClose: 1500,
        hideProgressBar: false,
        closeOnClick: true,
        pauseOnHover: false,
        draggable: false,
        progress: undefined,
        theme: "colored",
      });

      setTimeout(() => {
        clearAuth();
        localStorage.removeItem("token");
        window.location.href = "/login";
      }, 1600);
    } finally {
      setIsSigningOut(false);
    }
  };

  return (
    <header className="flex items-center justify-between px-6 py-4 w-full bg-gradient-to-r from-indigo-600 via-purple-600 to-blue-600 text-white shadow-xl border-b border-white/20 backdrop-blur-sm">
      <div className="flex items-center gap-4">
        {/* Bank Logo */}
        <div className="relative">
          <div className="bg-white/20 backdrop-blur-sm p-3 rounded-xl shadow-lg border border-white/30">
            <RiBankFill className="text-2xl text-white drop-shadow-sm" />
          </div>
          {/* Online indicator */}
          <div className="absolute -top-1 -right-1 w-3 h-3 bg-green-400 rounded-full border-2 border-white shadow-sm animate-pulse"></div>
        </div>

        {/* Bank Info */}
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold tracking-tight bg-gradient-to-r from-white to-blue-100 bg-clip-text text-transparent">
              {bankLabel} Assistant
            </h1>
            <FaShieldAlt className="text-green-300 text-sm" title="Secure Connection" />
          </div>
          <div className="flex items-center gap-3">
            <p className="text-sm text-blue-100/90 font-medium">
              AI-Powered Banking Support
            </p>
            <div className="flex items-center gap-1">
              <FaWifi className={`text-xs ${isOnline ? 'text-green-300' : 'text-red-300'}`} />
              <span className="text-xs text-blue-100/80">
                {isOnline ? 'Connected' : 'Offline'}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* User Section */}
      <div className="flex items-center gap-4">
        {/* User Profile */}
        <div className="hidden sm:flex items-center gap-3 bg-transparent backdrop-blur-sm px-4 py-1">
          <div className="relative">
            <FaUserCircle className="text-xl text-blue-100" />
            <div className="absolute -bottom-0.5 -right-0.5 w-3 h-3 bg-green-400 rounded-full border-2 border-white shadow-sm"></div>
          </div>
          <div className="text-left">
            <span className="text-sm font-semibold text-white block leading-tight">
              {firstName}
            </span>
            <span className="text-xs text-blue-100/70">
              (Premium Member)
            </span>
          </div>
        </div>

        {/* Logout Button */}
        <div className="relative group">
          <button
            onClick={handleLogout}
            title="Sign out securely"
            className={`relative p-1 rounded-full border-2 transition-all duration-300 transform ${
              isSigningOut
                ? "bg-gray-500/30 border-gray-400/50 cursor-not-allowed opacity-70 scale-95"
                : "bg-red-500/20 border-green-300/50 hover:bg-red-600 hover:border-red-400 hover:scale-105 hover:shadow-lg active:scale-95"
            }`}
            aria-label="Sign out securely"
            disabled={isSigningOut}
          >
            <FaSignOutAlt 
              className={`text-lg transition-colors duration-300 ${
                isSigningOut 
                  ? "text-gray-400" 
                  : "text-red-200 group-hover:text-white"
              }`} 
            />
            {isSigningOut && (
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
              </div>
            )}
          </button>
          
          {/* Tooltip */}
          <div className="absolute right-0 top-full mt-2 px-2 py-1 bg-gray-800 text-white text-xs rounded opacity-0 group-hover:opacity-100 transition-opacity duration-200 whitespace-nowrap z-50">
            {isSigningOut ? "Signing out..." : "Sign out securely"}
          </div>
        </div>
      </div>
    </header>
  );
}