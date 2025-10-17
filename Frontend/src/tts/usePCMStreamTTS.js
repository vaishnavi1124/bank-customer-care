// Customer-Care-Frontend\src\tts\usePCMStreamTTS.js

import { useRef } from "react";

function int16ToFloat32(int16) {
  const out = new Float32Array(int16.length);
  for (let i = 0; i < int16.length; i++) {
    const s = int16[i] < 0 ? int16[i] / 32768 : int16[i] / 32767;
    out[i] = Math.max(-1, Math.min(1, s));
  }
  return out;
}

export function usePCMStreamTTS({ endpoint = "/api/tts-pcm-stream", sampleRate = 24000 } = {}) {
  const acRef = useRef(null);
  const nodeRef = useRef(null);
  const streamingRef = useRef(false);

  async function ensureContext() {
    if (!acRef.current) {
      const ac = new (window.AudioContext || window.webkitAudioContext)({ sampleRate });
      acRef.current = ac;
    //   await ac.audioWorklet.addModule("/src/tts/pcm-worklet-processor.js");
    await ac.audioWorklet.addModule(new URL("./pcm-worklet-processor.js", import.meta.url));
      const node = new AudioWorkletNode(ac, "pcm-stream-processor", {
        numberOfInputs: 0, numberOfOutputs: 1, outputChannelCount: [1],
      });
      node.connect(ac.destination);
      nodeRef.current = node;
    }
    if (acRef.current.state === "suspended") await acRef.current.resume();
  }

  function reset() {
    streamingRef.current = false;
    nodeRef.current?.port.postMessage({ type: "clear" });
  }

  async function speak(text) {
    await ensureContext();
    reset();
    streamingRef.current = true;

    const res = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, format: "pcm_s16le", sampleRate }),
    });
    if (!res.ok || !res.body) {
      streamingRef.current = false;
      throw new Error(`TTS stream failed (${res.status})`);
    }

    const reader = res.body.getReader();
    const pump = async () => {
      const { done, value } = await reader.read();
      if (done) { streamingRef.current = false; return; }
      if (value?.byteLength) {
        const int16 = new Int16Array(value.buffer, value.byteOffset, Math.floor(value.byteLength / 2));
        const f32 = int16ToFloat32(int16);
        nodeRef.current?.port.postMessage({ type: "push-f32", payload: f32 }, [f32.buffer]);
      }
      await pump();
    };
    await pump();
  }

  function pause() { try { acRef.current?.suspend(); } catch {} }
  function stop()  { reset(); }

  return { speak, pause, stop, isStreaming: () => streamingRef.current };
}
