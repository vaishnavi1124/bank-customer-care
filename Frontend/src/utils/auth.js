// src/utils/auth.js
import Cookies from "js-cookie";

const TOKEN_KEY = "auth_token";
const COOKIE_USER_KEY = "auth_user";
const LOCAL_USER_KEY = "user";

// ✅ Set all credentials in cookies and localStorage
export const setAuth = (token, user) => {
  Cookies.set("auth_token", token, { expires: 1 });
  Cookies.set("auth_user", JSON.stringify(user), { expires: 1 });

  // ✅ Match keys based on actual backend structure
  if (user?.userId) Cookies.set("user_id", user.userId, { expires: 1 });
  if (user?.name) Cookies.set("username", user.name, { expires: 1 });

  // Optional if available:
  if (user?.email) Cookies.set("email", user.email, { expires: 1 });
  if (user?.role) Cookies.set("role", user.role, { expires: 1 });

  localStorage.setItem("user", JSON.stringify(user));
};

// ✅ Get auth token and user
export const getAuth = () => {
  const token = Cookies.get(TOKEN_KEY);
  const user = Cookies.get(COOKIE_USER_KEY);
  return token && user ? { token, user: JSON.parse(user) } : null;
};

// ✅ Clear all cookies and localStorage (logout)
export const clearAuth = () => {
  Cookies.remove(TOKEN_KEY);
  Cookies.remove(COOKIE_USER_KEY);
  Cookies.remove("email");
  Cookies.remove("role");
  Cookies.remove("user_id");
  Cookies.remove("username");

  localStorage.removeItem(LOCAL_USER_KEY);
};

// ✅ Fallback localStorage access
export const getUser = () => {
  const stored = localStorage.getItem(LOCAL_USER_KEY);
  return stored ? JSON.parse(stored) : null;
};

export const setUser = (user) => {
  localStorage.setItem(LOCAL_USER_KEY, JSON.stringify(user));
};

export const clearUser = () => {
  localStorage.removeItem(LOCAL_USER_KEY);
};

// ✅ Debug utility: Show all stored cookies in console
export const debugAuthCookies = () => {
  console.log("🔐 Current Cookies:");
  console.table(Cookies.get());
};
