// bank-care-frontend/src/components/Chatbot/NavLeft.jsx
import React, { useEffect, useState } from "react";
import { FaComments, FaTrash } from "react-icons/fa";

export default function NavLeft({ user, currentSession, onSelectSession, onClearAll }) {
  const [sessions, setSessions] = useState([]);

  // Load sessions from localStorage
  useEffect(() => {
    const keys = Object.keys(localStorage).filter((k) =>
      k.startsWith(`bank_chat_${user.userId}_session_`)
    );
    setSessions(keys);
  }, [user.userId, currentSession]);

  return (
    <div className="w-56 bg-slate-900 text-slate-200 flex flex-col border-r border-slate-700">
      <div className="p-3 font-semibold text-slate-100 border-b border-slate-700">
        💬 Chat History
      </div>

      <div className="flex-1 overflow-y-auto">
        {sessions.length === 0 ? (
          <p className="p-3 text-xs text-slate-400">No chats saved</p>
        ) : (
          sessions.map((key) => {
            const label = key.split("_session_")[1];
            return (
              <button
                key={key}
                onClick={() => onSelectSession(key)}
                className={`flex items-center gap-2 w-full text-left px-3 py-2 text-sm hover:bg-slate-800 ${
                  currentSession === key ? "bg-slate-800 font-semibold" : ""
                }`}
              >
                <FaComments className="text-slate-400" />
                {label}
              </button>
            );
          })
        )}
      </div>

      {sessions.length > 0 && (
        <button
          onClick={onClearAll}
          className="p-2 text-xs bg-red-600 text-white hover:bg-red-700 flex items-center justify-center gap-1"
        >
          <FaTrash /> Clear All
        </button>
      )}
    </div>
  );
}
