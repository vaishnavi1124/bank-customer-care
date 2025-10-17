// bank-care-frontend/src/components/Login.jsx
import Logo1 from "../assets/images/Logo1.png"; 
import React, { useState } from "react";
import {
  RiBankLine,
  RiShieldKeyholeLine,
  RiLockPasswordLine,
  RiMailSendLine,
} from "react-icons/ri";
import { BiUserCircle, BiLockAlt, BiIdCard, BiCalendar } from "react-icons/bi";
import { BsShieldCheck, BsArrowLeft } from "react-icons/bs";
import bankBackground from "../assets/images/bank-service-concept-facebook-cover-template/9094591.jpg";
import { toast } from "react-toastify";

export default function Login({ onLogin }) {
  const [step, setStep] = useState("login"); // login | forgot | reset
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [customerId, setCustomerId] = useState("");
  const [dob, setDob] = useState("");
  const [otp, setOtp] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [errors, setErrors] = useState({});

  // Use API base from .env (normalize trailing slash)
  const RAW_API_URL = import.meta.env.VITE_API_URL || "";
  const API_URL = RAW_API_URL.replace(/\/+$/, "");

  const validate = () => {
    const newErrors = {};
    if (step === "login") {
      if (!username) newErrors.username = "Username required";
      if (!password) newErrors.password = "Password required";
    } else if (step === "forgot") {
      if (!customerId) newErrors.customerId = "Customer ID required";
      if (!dob) newErrors.dob = "Date of birth required";
    } else if (step === "reset") {
      if (!otp) newErrors.otp = "OTP required";
      if (!newPassword) newErrors.newPassword = "New password required";
      if (newPassword && newPassword.length < 8)
        newErrors.newPassword = "Minimum 8 characters";
      if (newPassword !== confirmPassword)
        newErrors.confirmPassword = "Passwords don't match";
    }
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    if (!validate()) return;

    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Login failed");

      // ✅ notify + pass token + user up
      toast.success("✅ Logged in successfully", {
        position: "top-right",
        autoClose: 1200,
        theme: "colored",
      });

      onLogin(data.token, {
        userId: data.customer_id,
        name: data.username,
        bankName: data.bank_name,
      });
    } catch (err) {
      setErrors({ api: err.message });
      toast.error(`❌ ${err.message || "Login failed"}`, {
        position: "top-right",
        autoClose: 2000,
        theme: "colored",
      });
    } finally {
      setLoading(false);
    }
  };

  const handleForgotPassword = async (e) => {
    e.preventDefault();
    if (!validate()) return;

    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/forgot-password`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ customer_id: customerId, dob }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Request failed");

      toast.success("📩 OTP sent to your registered contact", {
        position: "top-right",
        autoClose: 1600,
        theme: "colored",
      });
      setStep("reset");
    } catch (err) {
      setErrors({ api: err.message });
      toast.error(`❌ ${err.message || "Request failed"}`, {
        position: "top-right",
        autoClose: 2000,
        theme: "colored",
      });
    } finally {
      setLoading(false);
    }
  };

  const handleResetPassword = async (e) => {
    e.preventDefault();
    if (!validate()) return;

    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/api/reset-password`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          customer_id: customerId,
          otp,
          new_password: newPassword,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Reset failed");

      toast.success("🔒 Password reset successful. Please login.", {
        position: "top-right",
        autoClose: 1600,
        theme: "colored",
      });
      setStep("login");
      setErrors({});
      setOtp("");
      setNewPassword("");
      setConfirmPassword("");
    } catch (err) {
      setErrors({ api: err.message });
      toast.error(`❌ ${err.message || "Reset failed"}`, {
        position: "top-right",
        autoClose: 2000,
        theme: "colored",
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative min-h-screen w-full bg-gradient-to-br from-slate-600 to-indigo-500 flex items-center justify-center p-4 overflow-hidden">
      {/* Background image with soft overlay for readability */}
      <img
        src={bankBackground}
        alt="Banking infographic background"
        className="absolute inset-0 w-full h-full object-cover"
      />
      <div className="absolute inset-0 bg-slate-900/40" />

      <div className="relative bg-white rounded-2xl shadow-xl w-full max-w-md overflow-hidden border border-gray-100">
        {/* Header */}
        <div className="bg-gradient-to-r from-blue-600 to-indigo-700 p-2 text-center text-white">
          <div className="flex justify-center mb-3">
            <RiBankLine className="text-4xl" />
          </div>
          <h2 className="text-2xl font-bold tracking-tight">
            {step === "login" && "Secure Banking Login"}
            {step === "forgot" && "Password Recovery"}
            {step === "reset" && "Reset Password"}
          </h2>
          <p className="text-blue-100 mt-1 text-sm">
            {step === "login" && "Access your banking services securely"}
            {step === "forgot" && "Verify your identity to continue"}
            {step === "reset" && "Create a new secure password"}
          </p>
        </div>

        {/* Form Container */}
        <div className="p-6">
          {errors.api && (
            <div className="bg-red-50 text-red-600 p-3 rounded-lg mb-4 text-sm flex items-center gap-2">
              <RiShieldKeyholeLine /> {errors.api}
            </div>
          )}

          {step === "login" && (
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Username
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <BiUserCircle className="text-gray-400" />
                  </div>
                  <input
                    type="text"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    className={`pl-10 w-full px-4 py-1 rounded-lg border ${errors.username ? "border-red-300" : "border-gray-300"
                      } focus:ring-2 focus:ring-blue-500 focus:border-blue-500`}
                    placeholder="Enter your username"
                  />
                </div>
                {errors.username && (
                  <p className="mt-1 text-sm text-red-600">
                    {errors.username}
                  </p>
                )}
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Password
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <BiLockAlt className="text-gray-400" />
                  </div>
                  <input
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className={`pl-10 w-full px-4 py-1 rounded-lg border ${errors.password ? "border-red-300" : "border-gray-300"
                      } focus:ring-2 focus:ring-blue-500 focus:border-blue-500`}
                    placeholder="Enter your password"
                  />
                </div>
                {errors.password && (
                  <p className="mt-1 text-sm text-red-600">
                    {errors.password}
                  </p>
                )}
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-1 bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-lg font-medium hover:opacity-90 transition-opacity flex items-center justify-center gap-2 disabled:opacity-70"
              >
                {loading ? (
                  <>
                    <svg
                      className="animate-spin -ml-1 mr-2 h-4 w-4 text-white"
                      xmlns="http://www.w3.org/2000/svg"
                      fill="none"
                      viewBox="0 0 24 24"
                    >
                      <circle
                        className="opacity-25"
                        cx="12"
                        cy="12"
                        r="10"
                        stroke="currentColor"
                        strokeWidth="4"
                      ></circle>
                      <path
                        className="opacity-75"
                        fill="currentColor"
                        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                      ></path>
                    </svg>
                    Signing In...
                  </>
                ) : (
                  <>
                    <RiShieldKeyholeLine /> Sign In
                  </>
                )}
              </button>

              <div className="text-center pt-2">
                <button
                  type="button"
                  onClick={() => setStep("forgot")}
                  className="text-sm text-blue-600 hover:text-blue-800 font-medium flex items-center justify-center gap-1 mx-auto"
                >
                  <RiLockPasswordLine /> Forgot Password?
                </button>
              </div>
            </form>
          )}

          {step === "forgot" && (
            <form onSubmit={handleForgotPassword} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Customer ID
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <BiIdCard className="text-gray-400" />
                  </div>
                  <input
                    type="text"
                    value={customerId}
                    onChange={(e) => setCustomerId(e.target.value)}
                    className={`pl-10 w-full px-4 py-1 rounded-lg border ${errors.customerId ? "border-red-300" : "border-gray-300"
                      } focus:ring-2 focus:ring-blue-500 focus:border-blue-500`}
                    placeholder="Enter your customer ID"
                  />
                </div>
                {errors.customerId && (
                  <p className="mt-1 text-sm text-red-600">
                    {errors.customerId}
                  </p>
                )}
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Date of Birth
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <BiCalendar className="text-gray-400" />
                  </div>
                  <input
                    type="date"
                    value={dob}
                    onChange={(e) => setDob(e.target.value)}
                    className={`pl-10 w-full px-4 py-1 rounded-lg border ${errors.dob ? "border-red-300" : "border-gray-300"
                      } focus:ring-2 focus:ring-blue-500 focus:border-blue-500`}
                  />
                </div>
                {errors.dob && (
                  <p className="mt-1 text-sm text-red-600">{errors.dob}</p>
                )}
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-1 bg-gradient-to-r from-yellow-500 to-yellow-600 text-white rounded-lg font-medium hover:opacity-90 transition-opacity flex items-center justify-center gap-2 disabled:opacity-70"
              >
                {loading ? (
                  <>
                    <svg
                      className="animate-spin -ml-1 mr-2 h-4 w-4 text-white"
                      xmlns="http://www.w3.org/2000/svg"
                      fill="none"
                      viewBox="0 0 24 24"
                    >
                      <circle
                        className="opacity-25"
                        cx="12"
                        cy="12"
                        r="10"
                        stroke="currentColor"
                        strokeWidth="4"
                      ></circle>
                      <path
                        className="opacity-75"
                        fill="currentColor"
                        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                      ></path>
                    </svg>
                    Verifying...
                  </>
                ) : (
                  <>
                    <RiMailSendLine /> Send OTP
                  </>
                )}
              </button>

              <div className="text-center pt-2">
                <button
                  type="button"
                  onClick={() => setStep("login")}
                  className="text-sm text-gray-600 hover:text-gray-800 font-medium flex items-center justify-center gap-1 mx-auto"
                >
                  <BsArrowLeft /> Back to Login
                </button>
              </div>
            </form>
          )}

          {step === "reset" && (
            <form onSubmit={handleResetPassword} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Verification OTP
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <RiMailSendLine className="text-gray-400" />
                  </div>
                  <input
                    type="text"
                    value={otp}
                    onChange={(e) => setOtp(e.target.value)}
                    className={`pl-10 w-full px-4 py-1 rounded-lg border ${errors.otp ? "border-red-300" : "border-gray-300"
                      } focus:ring-2 focus:ring-blue-500 focus:border-blue-500`}
                    placeholder="Enter 6-digit OTP"
                  />
                </div>
                {errors.otp && (
                  <p className="mt-1 text-sm text-red-600">{errors.otp}</p>
                )}
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  New Password
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <BiLockAlt className="text-gray-400" />
                  </div>
                  <input
                    type="password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    className={`pl-10 w-full px-4 py-1 rounded-lg border ${errors.newPassword ? "border-red-300" : "border-gray-300"
                      } focus:ring-2 focus:ring-blue-500 focus:border-blue-500`}
                    placeholder="Minimum 8 characters"
                  />
                </div>
                {errors.newPassword && (
                  <p className="mt-1 text-sm text-red-600">
                    {errors.newPassword}
                  </p>
                )}
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Confirm Password
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <BiLockAlt className="text-gray-400" />
                  </div>
                  <input
                    type="password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    className={`pl-10 w-full px-4 py-1 rounded-lg border ${errors.confirmPassword ? "border-red-300" : "border-gray-300"
                      } focus:ring-2 focus:ring-blue-500 focus:border-blue-500`}
                    placeholder="Re-enter your password"
                  />
                </div>
                {errors.confirmPassword && (
                  <p className="mt-1 text-sm text-red-600">
                    {errors.confirmPassword}
                  </p>
                )}
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-1 bg-gradient-to-r from-green-600 to-teal-600 text-white rounded-lg font-medium hover:opacity-90 transition-opacity flex items-center justify-center gap-2 disabled:opacity-70"
              >
                {loading ? (
                  <>
                    <svg
                      className="animate-spin -ml-1 mr-2 h-4 w-4 text-white"
                      xmlns="http://www.w3.org/2000/svg"
                      fill="none"
                      viewBox="0 0 24 24"
                    >
                      <circle
                        className="opacity-25"
                        cx="12"
                        cy="12"
                        r="10"
                        stroke="currentColor"
                        strokeWidth="4"
                      ></circle>
                      <path
                        className="opacity-75"
                        fill="currentColor"
                        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                      ></path>
                    </svg>
                    Resetting...
                  </>
                ) : (
                  <>
                    <RiLockPasswordLine /> Reset Password
                  </>
                )}
              </button>

              <div className="text-center pt-2">
                <button
                  type="button"
                  onClick={() => setStep("login")}
                  className="text-sm text-gray-600 hover:text-gray-800 font-medium flex items-center justify-center gap-1 mx-auto"
                >
                  <BsArrowLeft /> Back to Login
                </button>
              </div>
            </form>
          )}
        </div>

        {/* Footer */}
        <div className="bg-gray-50 px-6 py-4 border-t border-gray-200 text-center">
          <div className="flex items-center justify-center gap-4 mb-2">
            <span className="text-xs text-gray-500 flex items-center gap-1">
              <BsShieldCheck className="text-blue-500" /> Secure Login
            </span>
            <span className="text-xs text-gray-500 flex items-center gap-1">
              <RiBankLine className="text-blue-500" /> FDIC Insured
            </span>

            <span className="text-xs text-gray-500 flex items-center gap-1">
              <img
                src={Logo1}
                alt="GenIntel Logo"
                className="h-4 w-auto object-contain"
              />
              Powered By GenIntel
            </span>
          </div>
          <p className="text-xs text-gray-400">
            © {new Date().getFullYear()} Secure Banking. All rights reserved.
          </p>
        </div>
      </div>
    </div>
  );
}
