// bank-care-frontend/src/components/Chatbot/ChatMessage.jsx
import React, { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  FaUserCircle,
  FaRobot,
  FaClock,
  FaCheck,
  FaPlay,
  FaPause,
  FaThumbsUp,
  FaThumbsDown,
} from "react-icons/fa";
import "@fontsource/poppins/400.css";
import "@fontsource/poppins/600.css";

export default function ChatMessage({ message, scrollRef, onSuggestionClick }) {
  const isBot = message?.sender === "bot";
  const cleanedText = String(message?.text || "").trim();

  // ---------- Sanitize for Speech (only for TTS; UI still shows full markdown) ----------
  const sanitizeForSpeech = (text) => {
    if (!text) return "";

    let t = String(text);

    // 1) Remove fenced code blocks ```...``` and inline code `...`
    t = t.replace(/```[\s\S]*?```/g, " ");
    t = t.replace(/`{1,3}[^`]*`{1,3}/g, " ");

    // 2) Collapse Markdown links: [label](url) -> "label"
    t = t.replace(/\[([^\]]+)\]\(([^)]+)\)/g, "$1");

    // 3) Remove images: ![alt](url) -> "alt" (or blank if none)
    t = t.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, "$1");

    // 4) Strip markdown formatting symbols: # * _ ~ > { } [ ] | \ and similar
    t = t.replace(/[#*_~>{}\[\]\\|]/g, " ");

    // 5) Drop other noisy symbols often not useful in speech
    // Keep normal punctuation . , ! ? ' " ( ) : ; - and numbers/letters
    t = t.replace(/[@$%^&=+<>/]/g, " ");

    // 6) Replace multiple spaces/newlines with single space
    t = t.replace(/\s+/g, " ").trim();

    return t;
  };

  const spokenText = sanitizeForSpeech(cleanedText);

  // ---------- TTS ----------
  const [ttsSupported, setTtsSupported] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [selectedVoice, setSelectedVoice] = useState(null);
  const hasAutoSpokenRef = useRef(false);

  useEffect(() => {
    if (typeof window !== "undefined" && window.speechSynthesis) {
      setTtsSupported(true);
      const pickVoice = () => {
        const voices = window.speechSynthesis.getVoices();
        let indianFemale = voices.find(
          (v) =>
            (/Indian/i.test(v.name) || /en-IN/i.test(v.lang)) &&
            /(female|Neerja|Heera|Padma|Ananya)/i.test(v.name + v.voiceURI)
        );
        if (!indianFemale) {
          indianFemale =
            voices.find((v) => /en-IN/i.test(v.lang)) || voices[0];
        }
        setSelectedVoice(indianFemale || null);
      };
      pickVoice();
      window.speechSynthesis.onvoiceschanged = pickVoice;
    }
  }, []);

  const speakText = (text) => {
    if (!ttsSupported || !text) return;
    stopTTS();
    const u = new SpeechSynthesisUtterance(text);
    u.rate = 1.0;
    u.pitch = 1.02;
    u.volume = 1.0;
    if (selectedVoice) u.voice = selectedVoice;
    u.onstart = () => setIsSpeaking(true);
    u.onend = () => setIsSpeaking(false);
    window.speechSynthesis.speak(u);
  };

  const stopTTS = () => {
    try {
      if (window.speechSynthesis) window.speechSynthesis.cancel();
    } catch {}
    setIsSpeaking(false);
  };

  // Auto-speak bot messages (with sanitized text)
  useEffect(() => {
    if (isBot && spokenText && !hasAutoSpokenRef.current) {
      speakText(spokenText);
      hasAutoSpokenRef.current = true;
    }
  }, [isBot, spokenText]);

  const handleSingleSpeakButton = () => {
    if (isSpeaking) stopTTS();
    else speakText(spokenText);
  };

  return (
    <div
      className={`flex ${isBot ? "justify-start" : "justify-end"} mb-6 px-4`}
      ref={scrollRef}
    >
      <div
        className={`flex ${
          isBot ? "flex-row" : "flex-row-reverse"
        } items-start gap-2 max-w-4xl w-full`}
      >
        {/* Avatar */}
        <div className="flex-shrink-0">
          <div
            className={`w-7 h-7 rounded-full flex items-center justify-center shadow-lg ${
              isBot ? "bg-purple-500" : "bg-blue-500"
            }`}
          >
          {isBot ? (
              <FaRobot className="text-white text-lg" />
            ) : (
              <FaUserCircle className="text-white text-lg" />
            )}
          </div>
        </div>

        {/* Message Content */}
        <div
          className={`flex flex-col ${
            isBot ? "items-start" : "items-end"
          } flex-1 min-w-0`}
        >
          {/* Header */}
          <div
            className={`flex items-center gap-2 mb-2 ${
              isBot ? "flex-row" : "flex-row-reverse"
            }`}
          >
            <span className="text-sm font-semibold">
              {isBot ? "AI Assistant" : "You"}
            </span>
            <div className="flex items-center gap-1 text-xs text-gray-500">
              <FaClock className="text-xs" />
              <span>{message?.time}</span>
              {!isBot && <FaCheck className="text-xs text-green-500" />}
            </div>
          </div>

          {/* Bubble (UI shows full markdown with symbols intact) */}
          <div
            className={`px-3 py-2 rounded-2xl shadow-sm border border-blue-300 max-w-3xl ${
              isBot ? "bg-indigo-50 text-gray-800" : "bg-blue-500 text-white"
            }`}
          >
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {cleanedText}
            </ReactMarkdown>
          </div>

          {/* Controls (kept visible; TTS reads sanitized text) */}
          {isBot && (
            <div className="mt-2 flex items-center gap-2 flex-wrap">
              <button
                onClick={handleSingleSpeakButton}
                disabled={!ttsSupported || !spokenText}
                className="text-xs px-2 py-1 rounded-lg border shadow-sm flex items-center gap-1"
              >
                {isSpeaking ? <FaPause /> : <FaPlay />}
                <span>{isSpeaking ? "Stop" : "Listen"}</span>
              </button>
              <button className="text-xs px-2 py-1 rounded-lg border shadow-sm flex items-center gap-1">
                <FaThumbsUp /> Like
              </button>
              <button className="text-xs px-2 py-1 rounded-lg border shadow-sm flex items-center gap-1">
                <FaThumbsDown /> Dislike
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
