const KEY = "bank_user";

/**
 * Retrieve user object from localStorage
 * @returns {Object|null}
 */
export function getUser() {
  try {
    const user = localStorage.getItem(KEY);
    return user ? JSON.parse(user) : null;
  } catch (err) {
    console.error("Error parsing user from localStorage:", err);
    return null;
  }
}

/**
 * Save user object to localStorage
 * @param {Object} user
 */
export function setUser(user) {
  try {
    localStorage.setItem(KEY, JSON.stringify(user));
  } catch (err) {
    console.error("Error saving user to localStorage:", err);
  }
}

/**
 * Remove user from localStorage
 */
export function clearUser() {
  localStorage.removeItem(KEY);
}
