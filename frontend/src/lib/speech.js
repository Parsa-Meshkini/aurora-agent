// Voice in and out with the browser's Web Speech API. Nothing here talks to
// Aurora's server: the browser handles recognition and synthesis itself.
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";

const Recognition =
  typeof window !== "undefined" && (window.SpeechRecognition || window.webkitSpeechRecognition);

export const canListen = Boolean(Recognition);
export const canSpeak = typeof window !== "undefined" && "speechSynthesis" in window;

/**
 * Dictation. `start(base)` listens and calls onText(base + transcript) as
 * words arrive, then onDone(finalText) when the speaker pauses.
 */
export function useDictation({ onText, onDone }) {
  const [listening, setListening] = useState(false);
  const recognitionRef = useRef(null);
  const handlers = useRef({ onText, onDone });
  handlers.current = { onText, onDone };

  useEffect(() => () => recognitionRef.current?.abort(), []);

  const start = useCallback((base = "") => {
    if (!Recognition) return;
    const recognition = new Recognition();
    recognition.lang = navigator.language || "en-US";
    recognition.interimResults = true;
    recognition.continuous = false;
    const prefix = base.trim() ? `${base.trim()} ` : "";
    let text = prefix;
    recognition.onresult = (event) => {
      const transcript = Array.from(event.results, (r) => r[0].transcript).join("");
      text = prefix + transcript;
      handlers.current.onText(text);
    };
    recognition.onend = () => {
      setListening(false);
      recognitionRef.current = null;
      if (text.trim() && text !== prefix) handlers.current.onDone(text.trim());
    };
    recognition.onerror = () => {
      text = prefix; // denied mic, no speech, network: drop the partial
    };
    recognitionRef.current = recognition;
    setListening(true);
    recognition.start();
  }, []);

  const stop = useCallback(() => recognitionRef.current?.stop(), []);

  return { listening, start, stop };
}

// --- Speaking replies -----------------------------------------------------
// One shared "what is speaking now" value, so any Listen button can show stop
// for the reply that's playing, whoever started it.

let speakingKey = null;
const listeners = new Set();
const setSpeaking = (key) => {
  speakingKey = key;
  listeners.forEach((listener) => listener());
};
const subscribe = (listener) => {
  listeners.add(listener);
  return () => listeners.delete(listener);
};

/** Markdown reply -> something pleasant to hear (no citations, links or symbols). */
export function plainText(markdown) {
  return markdown
    .replace(/```[\s\S]*?```/g, " (code omitted) ")
    .replace(/\[(\d{1,2}(?:\s*,\s*\d{1,2})*)\]/g, "")
    .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
    .replace(/[*_`#>|]/g, "")
    .replace(/^\s*[-+]\s+/gm, "")
    .replace(/\s+/g, " ")
    .trim();
}

export function speak(key, markdown) {
  if (!canSpeak) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(plainText(markdown));
  utterance.lang = navigator.language || "en-US";
  utterance.onend = utterance.onerror = () => {
    if (speakingKey === key) setSpeaking(null);
  };
  setSpeaking(key);
  window.speechSynthesis.speak(utterance);
}

export function stopSpeaking() {
  if (!canSpeak) return;
  window.speechSynthesis.cancel();
  setSpeaking(null);
}

/** Whether reply `key` is being read aloud right now. */
export function useIsSpeaking(key) {
  return useSyncExternalStore(subscribe, () => speakingKey === key);
}
