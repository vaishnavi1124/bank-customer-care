// Customer-Care-Frontend\src\tts\pcm-worklet-processor.js

class PCMQueue {
  constructor() { this.queue = []; this.total = 0; }
  push(f32) { if (!f32?.length) return; this.queue.push(f32); this.total += f32.length; }
  pop(n) {
    const out = new Float32Array(n);
    let off = 0;
    while (off < n && this.queue.length) {
      const head = this.queue[0];
      const need = n - off;
      if (head.length <= need) { out.set(head, off); off += head.length; this.queue.shift(); }
      else { out.set(head.subarray(0, need), off); this.queue[0] = head.subarray(need); off += need; }
    }
    this.total -= off; if (this.total < 0) this.total = 0;
    return out;
  }
  clear() { this.queue = []; this.total = 0; }
}

class PCMStreamProcessor extends AudioWorkletProcessor {
  constructor() {
    super(); this.buf = new PCMQueue();
    this.port.onmessage = (e) => {
      const { type, payload } = e.data || {};
      if (type === "push-f32") this.buf.push(payload);
      else if (type === "clear") this.buf.clear();
    };
  }
  process(_inputs, outputs) {
    const outCh = outputs[0][0];
    outCh.set(this.buf.pop(outCh.length));
    return true;
  }
}
registerProcessor("pcm-stream-processor", PCMStreamProcessor);


