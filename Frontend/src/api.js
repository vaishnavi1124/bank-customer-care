// // // 📁 bank-care-frontend/src/api.js
// // const BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

// // export async function sendMessage(query, customerId) {
// //   const response = await fetch(`${BASE_URL}/api/chat`, {
// //     method: "POST",
// //     headers: {
// //       "Content-Type": "application/json",
// //     },
// //     body: JSON.stringify({ query, customer_id: customerId }),
// //   });

// //   if (!response.ok) {
// //     const errorData = await response.json();
// //     throw new Error(errorData.detail || "Server error");
// //   }

// //   return await response.json();
// // }

// // bank-care-frontend\src\api.js
// import Cookies from "js-cookie";

// const BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

// // API Configuration
// const API_CONFIG = {
//   timeout: 30000, // 30 seconds timeout
//   retries: 3,
//   retryDelay: 1000, // 1 second
// };

// // Utility function to handle delays
// const delay = (ms) => new Promise(resolve => setTimeout(resolve, ms));

// // Enhanced fetch with timeout
// async function fetchWithTimeout(url, options = {}) {
//   const controller = new AbortController();
//   const timeoutId = setTimeout(() => controller.abort(), API_CONFIG.timeout);

//   try {
//     const response = await fetch(url, {
//       ...options,
//       signal: controller.signal,
//     });
//     clearTimeout(timeoutId);
//     return response;
//   } catch (error) {
//     clearTimeout(timeoutId);
//     if (error.name === 'AbortError') {
//       throw new Error('Request timeout - please check your connection and try again');
//     }
//     throw error;
//   }
// }

// // ✅ Inject Authorization Header Helper
// function getAuthHeaders() {
//   const token = Cookies.get("auth_token");
//   return {
//     "Content-Type": "application/json",
//     "Accept": "application/json",
//     ...(token && { "Authorization": `Bearer ${token}` }),
//   };
// }

// // Enhanced sendMessage with retry logic and better error handling
// export async function sendMessage(query, customerId) {
//   if (!query || typeof query !== 'string' || query.trim().length === 0) {
//     throw new Error('Please enter a valid message');
//   }

//   if (!customerId) {
//     throw new Error('User session invalid. Please log in again.');
//   }

//   let lastError;

//   for (let attempt = 1; attempt <= API_CONFIG.retries; attempt++) {
//     try {
//       const response = await fetchWithTimeout(`${BASE_URL}/api/chat`, {
//         method: "POST",
//         headers: getAuthHeaders(), // ✅ Inject auth token
//         body: JSON.stringify({ 
//           query: query.trim(), 
//           customer_id: customerId 
//         }),
//       });

//       if (!response.ok) {
//         const errorData = await response.json().catch(() => ({}));

//         switch (response.status) {
//           case 400: throw new Error(errorData.detail || "Invalid request. Please check your input.");
//           case 401: throw new Error("Authentication failed. Please log in again.");
//           case 403: throw new Error("Access denied. Please contact support.");
//           case 404: throw new Error("Service not found. Please contact support.");
//           case 429: throw new Error("Too many requests. Please wait a moment and try again.");
//           case 500: throw new Error("Server error. Our team has been notified.");
//           case 503: throw new Error("Service temporarily unavailable. Please try again later.");
//           default: throw new Error(errorData.detail || `Server error (${response.status})`);
//         }
//       }

//       const data = await response.json();

//       if (!data || typeof data !== 'object' || !data.response) {
//         throw new Error('Invalid or empty response from assistant');
//       }

//       return {
//         response: data.response,
//         timestamp: data.timestamp || new Date().toISOString(),
//         conversationId: data.conversation_id,
//         ...data
//       };

//     } catch (error) {
//       lastError = error;

//       if (error.message.includes('Please enter a valid message') ||
//           error.message.includes('User session invalid') ||
//           error.message.includes('Authentication failed') ||
//           error.message.includes('Access denied')) {
//         throw error;
//       }

//       console.warn(`API request attempt ${attempt} failed:`, error.message);

//       if (attempt < API_CONFIG.retries) {
//         const delayTime = API_CONFIG.retryDelay * Math.pow(2, attempt - 1);
//         await delay(delayTime);
//       }
//     }
//   }

//   throw new Error(lastError?.message || 'Unable to connect to the server. Please check your internet connection and try again.');
// }

// // Add token to headers for GET APIs too
// export async function getUserProfile(customerId) {
//   try {
//     const response = await fetchWithTimeout(`${BASE_URL}/api/user/${customerId}`, {
//       method: "GET",
//       headers: getAuthHeaders(),
//     });

//     if (!response.ok) {
//       throw new Error('Failed to fetch user profile');
//     }

//     return await response.json();
//   } catch (error) {
//     console.error('Error fetching user profile:', error);
//     throw error;
//   }
// }

// export async function getChatHistory(customerId, limit = 50) {
//   try {
//     const response = await fetchWithTimeout(
//       `${BASE_URL}/api/chat/history/${customerId}?limit=${limit}`, 
//       {
//         method: "GET",
//         headers: getAuthHeaders(),
//       }
//     );

//     if (!response.ok) {
//       throw new Error('Failed to fetch chat history');
//     }

//     return await response.json();
//   } catch (error) {
//     console.error('Error fetching chat history:', error);
//     throw error;
//   }
// }

// export async function clearChatHistory(customerId) {
//   try {
//     const response = await fetchWithTimeout(
//       `${BASE_URL}/api/chat/history/${customerId}`, 
//       {
//         method: "DELETE",
//         headers: getAuthHeaders(),
//       }
//     );

//     if (!response.ok) {
//       throw new Error('Failed to clear chat history');
//     }

//     return await response.json();
//   } catch (error) {
//     console.error('Error clearing chat history:', error);
//     throw error;
//   }
// }

// export async function checkApiHealth() {
//   try {
//     const response = await fetchWithTimeout(`${BASE_URL}/health`, {
//       method: "GET",
//       headers: getAuthHeaders(),
//     });

//     return response.ok;
//   } catch (error) {
//     console.error('API health check failed:', error);
//     return false;
//   }
// }

// export function getConnectionStatus() {
//   return {
//     online: navigator.onLine,
//     baseUrl: BASE_URL,
//     timestamp: new Date().toISOString(),
//   };
// }

// export const apiConfig = {
//   baseUrl: BASE_URL,
//   timeout: API_CONFIG.timeout,
//   retries: API_CONFIG.retries,
//   retryDelay: API_CONFIG.retryDelay,
// };



// bank-care-frontend/src/api.js
import Cookies from "js-cookie";

const BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

// API Configuration
const API_CONFIG = {
  timeout: 30000, // 30 seconds timeout
  retries: 3,
  retryDelay: 1000, // 1 second
};

// Utility function to handle delays
const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// Enhanced fetch with timeout
async function fetchWithTimeout(url, options = {}) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), API_CONFIG.timeout);

  try {
    const response = await fetch(url, { ...options, signal: controller.signal });
    clearTimeout(timeoutId);
    return response;
  } catch (error) {
    clearTimeout(timeoutId);
    if (error.name === "AbortError") {
      throw new Error("Request timeout - please check your connection and try again");
    }
    throw error;
  }
}

// ✅ Inject Authorization Header Helper
function getAuthHeaders() {
  const token = Cookies.get("auth_token");
  return {
    "Content-Type": "application/json",
    Accept: "application/json",
    ...(token && { Authorization: `Bearer ${token}` }),
  };
}

// ✅ Normalize/parse suggestions (supports string or array from backend)
function parseSuggestions(raw) {
  if (!raw) return [];
  if (Array.isArray(raw)) {
    return raw
      .filter(Boolean)
      .map((s) => String(s).trim())
      .filter(Boolean);
  }
  // string: extract bullet lines beginning with - or •
  const lines = String(raw).split("\n");
  const picks = [];
  for (const line of lines) {
    const m = line.match(/^\s*[-•]\s*(.*)$/);
    if (m && m[1]) {
      let t = m[1].trim();
      t = t.replace(/^\*+|\*+$/g, ""); // strip surrounding *
      t = t.replace(/^"(.*)"$/, "$1"); // strip quotes
      if (t) picks.push(t);
    }
  }
  return picks;
}

// Enhanced sendMessage with retry logic and better error handling
export async function sendMessage(query, customerId) {
  if (!query || typeof query !== "string" || query.trim().length === 0) {
    throw new Error("Please enter a valid message");
  }
  if (!customerId) {
    throw new Error("User session invalid. Please log in again.");
  }

  let lastError;

  for (let attempt = 1; attempt <= API_CONFIG.retries; attempt++) {
    try {
      const response = await fetchWithTimeout(`${BASE_URL}/api/chat`, {
        method: "POST",
        headers: getAuthHeaders(),
        body: JSON.stringify({
          query: query.trim(),
          customer_id: customerId,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        switch (response.status) {
          case 400: throw new Error(errorData.detail || "Invalid request. Please check your input.");
          case 401: throw new Error("Authentication failed. Please log in again.");
          case 403: throw new Error("Access denied. Please contact support.");
          case 404: throw new Error("Service not found. Please contact support.");
          case 429: throw new Error("Too many requests. Please wait a moment and try again.");
          case 500: throw new Error("Server error. Our team has been notified.");
          case 503: throw new Error("Service temporarily unavailable. Please try again later.");
          default: throw new Error(errorData.detail || `Server error (${response.status})`);
        }
      }

      const data = await response.json();

      // ✅ Support both old {response} and new {answer,suggestions}
      const responseText = (data && (data.answer || data.response)) || "";
      if (!responseText) throw new Error("Invalid or empty response from assistant");

      const normalizedSuggestions = parseSuggestions(data?.suggestions);

      // IMPORTANT: spread FIRST, then override with normalized fields
      return {
        ...data, // may include raw suggestions from backend
        response: responseText,
        suggestions: normalizedSuggestions, // ✅ ensure normalized wins
        timestamp: data.timestamp || new Date().toISOString(),
        conversation_id: data.conversation_id || data.conversationId,
      };
    } catch (error) {
      lastError = error;

      if (
        error.message.includes("Please enter a valid message") ||
        error.message.includes("User session invalid") ||
        error.message.includes("Authentication failed") ||
        error.message.includes("Access denied")
      ) {
        throw error;
      }

      if (attempt < API_CONFIG.retries) {
        const delayTime = API_CONFIG.retryDelay * Math.pow(2, attempt - 1);
        await delay(delayTime);
      }
    }
  }

  throw new Error(
    lastError?.message || "Unable to connect to the server. Please check your internet connection and try again."
  );
}

// GET helpers
export async function getUserProfile(customerId) {
  const res = await fetchWithTimeout(`${BASE_URL}/api/user/${customerId}`, {
    method: "GET",
    headers: getAuthHeaders(),
  });
  if (!res.ok) throw new Error("Failed to fetch user profile");
  return await res.json();
}

export async function getChatHistory(customerId, limit = 50) {
  const res = await fetchWithTimeout(`${BASE_URL}/api/chat/history/${customerId}?limit=${limit}`, {
    method: "GET",
    headers: getAuthHeaders(),
  });
  if (!res.ok) throw new Error("Failed to fetch chat history");
  return await res.json();
}

export async function clearChatHistory(customerId) {
  const res = await fetchWithTimeout(`${BASE_URL}/api/chat/history/${customerId}`, {
    method: "DELETE",
    headers: getAuthHeaders(),
  });
  if (!res.ok) throw new Error("Failed to clear chat history");
  return await res.json();
}

export async function checkApiHealth() {
  try {
    const res = await fetchWithTimeout(`${BASE_URL}/health`, {
      method: "GET",
      headers: getAuthHeaders(),
    });
    return res.ok;
  } catch {
    return false;
  }
}

export function getConnectionStatus() {
  return {
    online: navigator.onLine,
    baseUrl: BASE_URL,
    timestamp: new Date().toISOString(),
  };
}

export const apiConfig = {
  baseUrl: BASE_URL,
  timeout: API_CONFIG.timeout,
  retries: API_CONFIG.retries,
  retryDelay: API_CONFIG.retryDelay,
};
