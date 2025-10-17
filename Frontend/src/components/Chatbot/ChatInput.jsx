// // bank-care-frontend/src/components/Chatbot/ChatInput.jsx
// import React, { useState, useRef, useEffect } from "react";
// import { FaPaperPlane } from "react-icons/fa";

// export default function ChatInput({ onSend, loading }) {
//   const [input, setInput] = useState("");
//   const typeSoundRef = useRef(null);
//   const sendSoundRef = useRef(null);

//   // Preload sounds
//   useEffect(() => {
//     typeSoundRef.current = new Audio("/sounds/sound-1-167181.mp3");
//     sendSoundRef.current = new Audio("/sounds/keyboard-typing-one-short-1-292590.mp3");

//     // Adjust volume
//     typeSoundRef.current.volume = 0.4;
//     sendSoundRef.current.volume = 0.5;
//   }, []);

//   const playTypeSound = () => {
//     if (typeSoundRef.current) {
//       typeSoundRef.current.currentTime = 0;
//       typeSoundRef.current.play().catch(() => {});
//     }
//   };

//   const playSendSound = () => {
//     if (sendSoundRef.current) {
//       sendSoundRef.current.currentTime = 0;
//       sendSoundRef.current.play().catch(() => {});
//     }
//   };

//   const handleSend = (e) => {
//     e.preventDefault();
//     if (!input.trim()) return;
//     onSend(input);
//     setInput("");
//     playSendSound();
//   };

//   const handleChange = (e) => {
//     const val = e.target.value;
//     if (val.length > input.length) {
//       playTypeSound();
//     }
//     setInput(val);
//   };

//   return (
//     <form
//       onSubmit={handleSend}
//       className="flex items-center gap-2 px-4 py-3 border-t bg-white"
//     >
//       <input
//         type="text"
//         placeholder="Type your message..."
//         value={input}
//         onChange={handleChange}
//         disabled={loading}
//         autoFocus
//         className="flex-grow px-4 py-1 border border-gray-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-blue-400 disabled:bg-gray-100"
//       />
//       <button
//         type="submit"
//         disabled={loading || !input.trim()}
//         className={`p-2 rounded-lg text-white flex items-center justify-center transition ${
//           loading || !input.trim()
//             ? "bg-gray-400 cursor-not-allowed"
//             : "bg-blue-600 hover:bg-blue-700"
//         }`}
//         title="Send"
//         aria-label="Send message"
//       >
//         <FaPaperPlane />
//       </button>
//     </form>
//   );
// }



// bank-care-frontend/src/components/Chatbot/ChatInput.jsx
import React, { useState, useRef, useEffect } from "react";
import { FaPaperPlane, FaMicrophone, FaMicrophoneSlash } from "react-icons/fa";

export default function ChatInput({ onSend, loading }) {
  const [input, setInput] = useState("");

  // 🔊 existing sounds
  const typeSoundRef = useRef(null);
  const sendSoundRef = useRef(null);

  // 🎙️ voice input (SpeechRecognition)
  const recognitionRef = useRef(null);
  const [recognitionSupported, setRecognitionSupported] = useState(false);
  const [recognizing, setRecognizing] = useState(false);
  const [voiceHint, setVoiceHint] = useState("");
  const [interimText, setInterimText] = useState("");

  // Preload sounds (original)
  useEffect(() => {
    try {
      typeSoundRef.current = new Audio("/sounds/sound-1-167181.mp3");
      sendSoundRef.current = new Audio("/sounds/keyboard-typing-one-short-1-292590.mp3");
      typeSoundRef.current.volume = 0.4;
      sendSoundRef.current.volume = 0.5;
    } catch {
      /* no-op */
    }
  }, []);

  // Detect SpeechRecognition support and initialize lazily
  useEffect(() => {
    const SR =
      (typeof window !== "undefined" && (window.SpeechRecognition || window.webkitSpeechRecognition)) ||
      null;
    setRecognitionSupported(!!SR);

    return () => {
      // cleanup on unmount
      try {
        if (recognitionRef.current) {
          recognitionRef.current.onresult = null;
          recognitionRef.current.onend = null;
          recognitionRef.current.onstart = null;
          recognitionRef.current.onerror = null;
          recognitionRef.current.abort?.();
          recognitionRef.current.stop?.();
          recognitionRef.current = null;
        }
      } catch {
        /* no-op */
      }
    };
  }, []);

  const ensureRecognition = () => {
    if (recognitionRef.current) return recognitionRef.current;
    const SR =
      (typeof window !== "undefined" && (window.SpeechRecognition || window.webkitSpeechRecognition)) ||
      null;
    if (!SR) return null;

    const rec = new SR();
    rec.lang = (typeof navigator !== "undefined" && navigator.language) || "en-US";
    rec.continuous = true;       // keep listening until user stops
    rec.interimResults = true;   // stream partial text

    rec.onstart = () => {
      setRecognizing(true);
      setVoiceHint("Listening…");
      setInterimText("");
    };

    rec.onresult = (event) => {
      try {
        let finalChunk = "";
        let interimChunk = "";
        for (let i = event.resultIndex; i < event.results.length; i++) {
          const res = event.results[i];
          if (res.isFinal) {
            finalChunk += res[0].transcript;
          } else {
            interimChunk += res[0].transcript;
          }
        }

        // append finalized words to input
        if (finalChunk.trim()) {
          const spaced = (input ? input + " " : "") + finalChunk.trim();
          setInput(spaced);
          // play keystroke sound to give feedback on capture
          if (typeSoundRef.current) {
            typeSoundRef.current.currentTime = 0;
            typeSoundRef.current.play().catch(() => {});
          }
        }
        // show live interim text separately (not committed yet)
        setInterimText(interimChunk);
        setVoiceHint(interimChunk ? "Listening… (partial)" : "Listening…");
      } catch {
        /* no-op */
      }
    };

    rec.onerror = (e) => {
      setVoiceHint(
        e?.error === "not-allowed"
          ? "Mic permission denied."
          : e?.error === "no-speech"
          ? "No speech detected."
          : "Voice input error."
      );
    };

    rec.onend = () => {
      setRecognizing(false);
      setInterimText("");
      // keep the last hint for a moment, then clear
      setTimeout(() => setVoiceHint(""), 1200);
    };

    recognitionRef.current = rec;
    return rec;
  };

  const toggleVoice = () => {
    if (!recognitionSupported) return;
    const rec = ensureRecognition();
    if (!rec) return;

    try {
      if (recognizing) {
        rec.stop();
      } else {
        // Some browsers require user interaction; start may throw if permissions missing
        rec.start();
      }
    } catch {
      // ignore start/stop race errors
    }
  };

  const playTypeSound = () => {
    if (typeSoundRef.current) {
      typeSoundRef.current.currentTime = 0;
      typeSoundRef.current.play().catch(() => {});
    }
  };

  const playSendSound = () => {
    if (sendSoundRef.current) {
      sendSoundRef.current.currentTime = 0;
      sendSoundRef.current.play().catch(() => {});
    }
  };

  const handleSend = (e) => {
    e.preventDefault();
    if (!input.trim()) return;
    onSend(input.trim());
    setInput("");
    setInterimText("");
    setVoiceHint("");
    playSendSound();
    // stop voice capture after a send (optional but clean UX)
    try {
      recognitionRef.current?.stop?.();
    } catch {}
  };

  const handleChange = (e) => {
    const val = e.target.value;
    if (val.length > input.length) {
      playTypeSound();
    }
    setInput(val);
  };

  return (
    <form onSubmit={handleSend} className="flex flex-col gap-1 px-4 py-3 border-t bg-white">
      {/* input row */}
      <div className="flex items-center gap-2">
        <input
          type="text"
          placeholder="Type your message or use the mic…"
          value={input + (interimText ? ` ${interimText}` : "")}
          onChange={handleChange}
          disabled={loading}
          autoFocus
          className="flex-grow px-4 py-1 border border-gray-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-blue-400 disabled:bg-gray-100"
        />

        {/* 🎙️ Voice toggle button */}
        <button
          type="button"
          onClick={toggleVoice}
          disabled={loading || !recognitionSupported}
          aria-pressed={recognizing}
          className={`p-2 rounded-lg flex items-center justify-center transition border ${
            loading || !recognitionSupported
              ? "bg-gray-100 text-gray-400 border-gray-200 cursor-not-allowed"
              : recognizing
              ? "bg-red-50 text-red-600 border-red-200 hover:bg-red-100"
              : "bg-white text-indigo-600 border-indigo-200 hover:bg-indigo-50"
          }`}
          title={
            !recognitionSupported
              ? "Voice input not supported in this browser"
              : recognizing
              ? "Stop voice input"
              : "Start voice input"
          }
          aria-label={recognizing ? "Stop voice input" : "Start voice input"}
        >
          {recognizing ? <FaMicrophoneSlash /> : <FaMicrophone />}
        </button>

        {/* 📨 Send button (original) */}
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className={`p-2 rounded-lg text-white flex items-center justify-center transition ${
            loading || !input.trim()
              ? "bg-gray-400 cursor-not-allowed"
              : "bg-blue-600 hover:bg-blue-700"
          }`}
          title="Send"
          aria-label="Send message"
        >
          <FaPaperPlane />
        </button>
      </div>

      {/* tiny status row */}
      <div className="flex items-center justify-between">
        <span className="text-[10px] text-gray-500">
          {recognitionSupported
            ? recognizing
              ? voiceHint || "Listening…"
              : voiceHint
            : ""}
        </span>
        {recognizing && (
          <span className="text-[10px] text-gray-500 flex items-center gap-1">
            <span className="w-2 h-2 rounded-full bg-red-500 animate-pulse inline-block" />
            Recording…
          </span>
        )}
      </div>
    </form>
  );
}
