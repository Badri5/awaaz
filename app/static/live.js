// Gemini Live: a real-time spoken conversation. The microphone streams to Gemini and its voice streams back,
// so it can be interrupted like a person. Our server only provides a short-lived token and the session setup.
function toBase64(buffer) {
  const bytes = new Uint8Array(buffer);
  let binary = "";
  for (let i = 0; i < bytes.length; i += 0x8000) binary += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return btoa(binary);
}

// Getting a session ready (a fresh single-use token plus the setup) takes a second or two, so pages fetch one in
// the background and keep it fresh. Tapping the mic then connects straight away. Tokens allow a new session for
// one minute, so anything older than 45 seconds is fetched again.
const liveCache = {};
function prefetchLive(url) {
  const hit = liveCache[url];
  if (hit && Date.now() - hit.at < 45000) return hit.promise;
  const promise = api(url);
  promise.catch(() => delete liveCache[url]);
  liveCache[url] = { at: Date.now(), promise };
  return promise;
}
function takeLive(url) {
  const hit = liveCache[url];
  delete liveCache[url]; // single use
  return hit && Date.now() - hit.at < 45000 ? hit.promise : api(url);
}

// Keep one session ready while someone is using the page (not forever on an idle screen).
function keepLiveWarm(urlFn) {
  let last = 0;
  const warm = () => {
    const url = urlFn();
    if (!url || document.hidden || Date.now() - last < 40000) return;
    last = Date.now();
    prefetchLive(url).catch(() => {});
  };
  warm();
  for (const ev of ["pointermove", "pointerdown", "keydown", "touchstart", "focus", "visibilitychange"]) window.addEventListener(ev, warm, { passive: true });
  return () => { last = 0; warm(); }; // call when the language or voice changes
}

class LiveConversation {
  constructor(options) {
    this.o = options; // residentId, lang, voice, and callbacks: onState, onUserText, onModelText, onLevel, onTool, onProblem, onClosed
    this.sources = new Set();
    this.playAt = 0;
    this.ready = false;
    this.closed = false;
    this.userText = "";
    this.modelText = "";
    this.peak = 0;
    this.quietUntil = 0;
    this.echo = 0; // loudest echo heard while Gemini speaks, to set how loud a real interruption must be
  }

  bargeIn() { return Math.max(0.08, this.echo * 2.5); }

  async start() {
    const o = this.o;
    o.onState("thinking");
    // Ask for the microphone and the session at the same time: whichever is slower sets the wait, not both.
    const sessionPromise = takeLive(o.sessionUrl || `/api/live/session?resident_id=${o.residentId}&lang=${o.lang}&voice=${o.voice}`);
    sessionPromise.catch(() => {});
    const chosen = store("awaaz-mic");
    try {
      this.stream = await navigator.mediaDevices.getUserMedia({ audio: {
        echoCancellation: true, noiseSuppression: true, autoGainControl: true,
        ...(chosen ? { deviceId: { exact: chosen } } : {}) } });
    } catch (e) {
      if (e.name === "OverconstrainedError" && chosen) { store("awaaz-mic", ""); return this.start(); }
      throw new Error(e.name === "NotAllowedError" ? "not-allowed" : "audio-capture");
    }
    const session = await sessionPromise;
    this.inCtx = new AudioContext({ sampleRate: 16000 });
    this.outCtx = new AudioContext({ sampleRate: 24000 });
    await Promise.all([this.inCtx.resume(), this.outCtx.resume()]);
    await this.inCtx.audioWorklet.addModule("/static/pcm-recorder.js");
    this.recorder = new AudioWorkletNode(this.inCtx, "pcm-recorder");
    const mute = this.inCtx.createGain();
    mute.gain.value = 0; // keeps the worklet running without playing the microphone back
    this.inCtx.createMediaStreamSource(this.stream).connect(this.recorder).connect(mute).connect(this.inCtx.destination);
    this.startedAt = Date.now();
    this.recorder.port.onmessage = ({ data }) => {
      o.onLevel(Math.min(1, data.rms / 0.12));
      if (this.sources.size > 0 && data.rms < 0.3) this.echo = Math.max(this.echo * 0.995, Math.min(data.rms, 0.06));
      this.peak = Math.max(this.peak, data.rms);
      if (!this.warned && Date.now() - this.startedAt > 4000 && this.peak < 0.0005) {
        this.warned = true; // the browser is giving us pure silence: wrong or virtual microphone
        o.onProblem("dead-mic");
      }
      // While Gemini is talking, its own voice comes back through laptop speakers into the microphone.
      // Send only clearly louder speech then (the resident talking over it), and silence otherwise,
      // so Gemini never answers its own echo. A short tail after it stops covers the room's echo.
      const talking = this.sources.size > 0 || Date.now() < this.quietUntil;
      if (talking && data.rms < this.bargeIn()) data.pcm = new ArrayBuffer(data.pcm.byteLength);
      if (this.ready && this.ws.readyState === 1) {
        this.ws.send(JSON.stringify({ realtimeInput: { audio: { data: toBase64(data.pcm), mimeType: "audio/pcm;rate=16000" } } }));
      }
    };

    this.ws = new WebSocket(session.url);
    this.ws.onopen = () => this.ws.send(JSON.stringify(session.setup));
    this.ws.onmessage = async (event) => {
      const text = typeof event.data === "string" ? event.data : await event.data.text();
      try { await this.handle(JSON.parse(text), session); } catch (e) { console.error(e); }
    };
    this.ws.onerror = () => o.onProblem("connection");
    this.ws.onclose = (event) => this.stop(event.reason || (event.code !== 1000 ? `closed (${event.code})` : ""));
    this.resetIdle();
  }

  async handle(msg, session) {
    const o = this.o;
    if (msg.setupComplete !== undefined) {
      this.ready = true;
      o.onState("listening");
      this.send({ realtimeInput: { text: o.greeting || session.greeting } }); // Gemini greets the person first
      return;
    }
    const sc = msg.serverContent;
    if (sc) {
      if (sc.interrupted) { this.stopPlayback(); this.newReply = true; } // the resident started talking
      for (const part of (sc.modelTurn && sc.modelTurn.parts) || []) {
        if (part.inlineData && part.inlineData.data) this.play(part.inlineData.data);
      }
      // The live transcript sometimes guesses a wrong language for soft or unclear speech (symbols like "¥ið.",
      // or Korean, Chinese, Arabic letters). Gemini answers from the audio, not this text, so such pieces are
      // simply not shown: only English, Telugu and Hindi letters reach the screen.
      const piece = sc.inputTranscription && sc.inputTranscription.text;
      const foreign = piece && /[^\s\d\p{P}\p{S}A-Za-z\u0900-\u097F\u0C00-\u0C7F]/u.test(piece);
      if (piece && !foreign && /[A-Za-z\u0900-\u097F\u0C00-\u0C7F]/.test(this.userText + piece)) {
        if (this.newUtterance) { this.userText = ""; this.newUtterance = false; }
        this.userText += sc.inputTranscription.text;
        this.newReply = true; // whatever Gemini says next answers this, so it starts a fresh reply on screen
        o.onUserText(this.userText.trim());
        this.resetIdle();
      }
      if (sc.outputTranscription && sc.outputTranscription.text) {
        if (this.newReply) { this.modelText = ""; this.newReply = false; }
        this.modelText += sc.outputTranscription.text;
        o.onModelText(this.modelText.trim());
      }
      if (sc.turnComplete || sc.generationComplete) {
        this.newReply = true;
        if (this.userText.trim()) this.lastUserText = this.userText.trim();
        this.newUtterance = true;
      }
    }
    if (msg.toolCall) {
      const responses = [];
      for (const call of msg.toolCall.functionCalls || []) {
        let response;
        try { response = await o.onTool(call.name, call.args || {}, (this.lastUserText || this.userText).trim()); }
        catch (e) { response = { error: e.message }; }
        responses.push({ id: call.id, name: call.name, response });
      }
      this.send({ toolResponse: { functionResponses: responses } });
    }
    if (msg.goAway) this.stop("session time is up");
  }

  play(b64) {
    const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
    const pcm = new Int16Array(bytes.buffer, 0, bytes.length >> 1);
    const buffer = this.outCtx.createBuffer(1, pcm.length, 24000);
    const ch = buffer.getChannelData(0);
    for (let i = 0; i < pcm.length; i++) ch[i] = pcm[i] / 0x8000;
    const src = this.outCtx.createBufferSource();
    src.buffer = buffer;
    src.connect(this.outCtx.destination);
    this.playAt = Math.max(this.playAt, this.outCtx.currentTime + 0.05);
    src.start(this.playAt);
    this.playAt += buffer.duration;
    this.sources.add(src);
    this.o.onState("speaking");
    src.onended = () => {
      this.sources.delete(src);
      if (!this.sources.size) this.quietUntil = Date.now() + 600;
      if (!this.sources.size && !this.closed) this.o.onState("listening");
    };
  }

  stopPlayback() {
    for (const src of this.sources) { try { src.stop(); } catch (e) { /* already stopped */ } }
    this.sources.clear();
    this.playAt = 0;
    if (!this.closed) this.o.onState("listening");
  }

  sendText(text) { this.send({ realtimeInput: { text } }); }

  send(message) { if (this.ws && this.ws.readyState === 1) this.ws.send(JSON.stringify(message)); }

  resetIdle() { // end quietly after 2 minutes without the resident speaking
    clearTimeout(this.idle);
    this.idle = setTimeout(() => this.stop("idle"), 120000);
  }

  stop(reason = "") {
    if (this.closed) return;
    this.closed = true;
    clearTimeout(this.idle);
    this.stopPlayback();
    try { this.ws && this.ws.close(); } catch (e) { /* closed */ }
    try { this.stream && this.stream.getTracks().forEach((t) => t.stop()); } catch (e) { /* stopped */ }
    try { this.inCtx && this.inCtx.close(); this.outCtx && this.outCtx.close(); } catch (e) { /* closed */ }
    this.o.onLevel(0);
    this.o.onClosed(reason);
  }
}
