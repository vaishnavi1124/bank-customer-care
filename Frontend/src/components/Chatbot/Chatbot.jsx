// bank-care-frontend/src/components/Chatbot/Chatbot.jsx
import React, { useState, useRef, useEffect } from "react";
import ChatHeader from "./ChatHeader";
import ChatMessage from "./ChatMessage";
import ChatInput from "./ChatInput";
import Loader from "./Loader";
import NavLeft from "./NavLeft"; // ✅ new sidebar
import { sendMessage } from "../../api";
import {
  FaTrash,
  FaRegLightbulb,
  FaShieldAlt,
  FaRobot,
} from "react-icons/fa";
import { RiBankLine } from "react-icons/ri";

const EXAMPLES = [
  "What is my account balance?",
  "Show my last 5 transactions.",
  "How do I update my address?",
  "What are the rules for FD premature withdrawal?",
  "Can I get a home loan?",
];

function getTime() {
  return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function cleanText(s = "") {
  return s.trim().replace(/[ \t]+/g, " ").replace(/\n{3,}/g, "\n\n");
}

export default function Chatbot({ user, onLogout }) {
  // ✅ Current session (per day basis for simplicity)
  const [currentSession, setCurrentSession] = useState(
    () => `bank_chat_${user.userId}_session_${new Date().toISOString().slice(0, 10)}`
  );

  // ✅ Load chat from session
  const [chat, setChat] = useState(() => {
    const stored = localStorage.getItem(currentSession);
    return stored ? JSON.parse(stored) : [];
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const lastMsgRef = useRef(null);
  const exampleSoundRef = useRef(null);

  const scrollToBottom = () => lastMsgRef.current?.scrollIntoView({ behavior: "smooth" });

  useEffect(() => {
    scrollToBottom();
    localStorage.setItem(currentSession, JSON.stringify(chat));
  }, [chat, currentSession]);

  useEffect(() => {
    exampleSoundRef.current = new Audio("/sounds/keyboard-typing-one-short-1-292590.mp3");
    exampleSoundRef.current.volume = 0.6;
  }, []);

  // ✅ Add default welcome message if chat empty
  useEffect(() => {
    if (chat.length === 0) {
      setChat([
        {
          sender: "bot",
          text: `👋 Welcome ${user.name.split(" ")[0]}! How can I help you today?`,
          time: getTime(),
        },
      ]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const addMessage = (msg) => setChat((c) => [...c, msg]);

  const handleSend = async (text) => {
    const cleaned = cleanText(text);
    if (!cleaned) return;

    setError("");
    addMessage({ sender: "user", text: cleaned, time: getTime() });
    setLoading(true);

    try {
      const res = await sendMessage(cleaned, user.userId);
      addMessage({
        sender: "bot",
        text: cleanText(res.response),
        time: getTime(),
        suggestions: Array.isArray(res.suggestions) ? res.suggestions : [],
      });
    } catch (err) {
      setError(err.message || "❌ Could not get response from server.");
      addMessage({
        sender: "bot",
        text: "Sorry, I couldn't process your request. Please try again later.",
        time: getTime(),
        suggestions: [],
      });
    }
    setLoading(false);
  };

  const handleExample = (ex) => {
    try {
      if (exampleSoundRef.current) {
        exampleSoundRef.current.currentTime = 0;
        exampleSoundRef.current.play().catch(() => {});
      }
    } catch {}
    handleSend(ex);
  };

  const handleClear = () => {
    if (window.confirm("Clear this chat?")) {
      setChat([]);
      localStorage.removeItem(currentSession);
    }
  };

  const handleSuggestionClick = (suggestionText) => {
    handleSend(suggestionText);
  };

  // ✅ Switch session
  const handleSelectSession = (key) => {
    setCurrentSession(key);
    const stored = localStorage.getItem(key);
    setChat(stored ? JSON.parse(stored) : []);
  };

  // ✅ Clear all sessions
  const handleClearAll = () => {
    if (window.confirm("Delete all chat history?")) {
      Object.keys(localStorage)
        .filter((k) => k.startsWith(`bank_chat_${user.userId}_session_`))
        .forEach((k) => localStorage.removeItem(k));
      const newSession = `bank_chat_${user.userId}_session_${new Date().toISOString().slice(0, 10)}`;
      setCurrentSession(newSession);
      setChat([]);
    }
  };

  return (
    <div className="flex h-screen">
      {/* Left Sidebar */}
      <NavLeft
        user={user}
        currentSession={currentSession}
        onSelectSession={handleSelectSession}
        onClearAll={handleClearAll}
      />

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col bg-gradient-to-br from-slate-100 to-indigo-100">
        <div className="max-w-auto mx-auto my-4 w-full bg-white rounded-2xl shadow-xl flex flex-col overflow-hidden border border-gray-200/60 flex-1">
          <ChatHeader user={user} onLogout={onLogout} />

          {/* Welcome + Examples */}
          <div className="bg-gradient-to-r from-blue-50 to-indigo-100 px-5 py-4 border-b border-indigo-200/50 relative">
            <div className="relative z-10 flex items-start gap-2.5">
              <div className="flex-shrink-0 bg-white/60 p-2 rounded-full border border-white/70 shadow-sm">
                <FaRobot className="text-black text-base" />
              </div>
              <div>
                <h3 className="text-sm font-semibold text-black mb-0.5">
                  Welcome back, {user.name.split(" ")[0]} 👋
                </h3>
                <p className="text-blue-900/90 text-xs">
                  Your secure banking assistant is ready to help.
                </p>
              </div>
            </div>

            <div className="relative z-10 flex flex-wrap gap-2 mt-3">
              {EXAMPLES.map((ex, i) => (
                <button
                  key={i}
                  onClick={() => handleExample(ex)}
                  className="flex items-center gap-1.5 px-3 py-1.5 bg-white/70 text-gray-800 text-xs rounded-lg hover:bg-white transition-all duration-150 border border-white shadow-sm"
                >
                  <FaRegLightbulb className="text-yellow-500" />
                  {ex}
                </button>
              ))}
              <button
                onClick={handleClear}
                className="flex items-center gap-1.5 px-3 py-1.5 bg-red-50 text-blue-500 text-xs rounded-lg hover:bg-red-100 transition-all duration-150 border border-red-100"
              >
                <FaTrash /> Clear
              </button>
            </div>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto px-5 py-4 space-y-3 bg-gradient-to-r from-blue-50 to-indigo-100">
            {chat.length === 0 && (
              <div className="flex flex-col items-center justify-center h-full py-10 text-center">
                <div className="bg-indigo-100/80 p-4 rounded-xl mb-3">
                  <RiBankLine className="text-indigo-600 text-3xl" />
                </div>
                <h4 className="text-gray-500 font-medium text-sm mb-0.5">No messages yet</h4>
                <p className="text-gray-400 text-xs max-w-sm">
                  Ask about your accounts, transactions, or banking services.
                </p>
              </div>
            )}

            {chat.map((msg, idx) => (
              <ChatMessage
                message={msg}
                key={idx}
                scrollRef={idx === chat.length - 1 ? lastMsgRef : null}
                onSuggestionClick={handleSuggestionClick}
              />
            ))}

            {loading && <Loader />}
          </div>

          {/* Error */}
          {error && (
            <div className="bg-gradient-to-r from-red-500/10 to-red-600/10 text-red-700 text-xs p-2.5 text-center border-t border-red-200/50 flex items-center justify-center gap-2">
              <FaShieldAlt className="text-red-500" />
              {error}
            </div>
          )}

          {/* Input */}
          <div className="border-t border-gray-200/60 bg-white">
            <ChatInput onSend={handleSend} loading={loading} />
          </div>
        </div>
      </div>
    </div>
  );
}
