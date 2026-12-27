/* The optional background score, synthesised with WebAudio. Off until the player turns it on. */
(function () {
  "use strict";

  if (!globalThis.AudioContext) return; // the button stays hidden

  const AHEAD = 0.2; // seconds scheduled in advance
  const LOOP = 32; // four bars of swung eighth notes
  const TEMPO = { calm: 84, chase: 126, urgent: 152 }; // beats per minute
  // MIDI notes in D minor, one row per bar: Dm9, Gm9, Eb major 7, A7 flat 9.
  const BASS = [[38, 41, 45, 44], [43, 46, 43, 40], [39, 46, 43, 46], [45, 43, 40, 37]];
  const CHORDS = [[65, 69, 72, 76], [65, 69, 70, 74], [67, 70, 74], [61, 67, 70]];
  const CHORD_AT = [3, 0, 3, 6]; // the eighth note of each bar where its chord falls

  const button = document.getElementById("sound");
  let on = false; // what the player wants. The browser may still be blocking it.
  try { on = localStorage.getItem("sound") === "on"; } catch { /* storage blocked: start with sound off */ }
  let mode = "calm";
  let ctx, limiter, vibes, tremolo, noise, bus, timer, sleep, step, next;

  const playing = () => on && ctx?.state === "running";

  function label() {
    button.setAttribute("aria-pressed", String(playing()));
    button.textContent = "Sound: " + (playing() ? "on" : "off");
  }

  function gain(level, to) {
    const node = ctx.createGain();
    node.gain.value = level;
    node.connect(to);
    return node;
  }

  function build() {
    ctx = new AudioContext();
    ctx.onstatechange = label;
    limiter = ctx.createDynamicsCompressor();
    limiter.threshold.value = -18;
    limiter.ratio.value = 12;
    limiter.connect(gain(0.3, ctx.destination));
    const wobble = ctx.createOscillator();
    wobble.frequency.value = 5;
    tremolo = ctx.createGain();
    tremolo.gain.value = 0.2;
    wobble.connect(tremolo);
    wobble.start();
    noise = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const samples = noise.getChannelData(0);
    for (let i = 0; i < samples.length; i++) samples[i] = Math.random() * 2 - 1;
  }

  // ---------- Instruments ----------

  // Every note starts and ends at silence, so its edges do not click.
  function shape(source, at, length, level, to) {
    const envelope = gain(0, to);
    envelope.gain.setValueAtTime(0, at);
    envelope.gain.linearRampToValueAtTime(level, at + 0.01);
    envelope.gain.exponentialRampToValueAtTime(0.0001, at + length);
    source.connect(envelope);
    source.start(at);
    source.stop(at + length + 0.02);
  }

  function tone(type, midi, at, length, level, to) {
    const source = ctx.createOscillator();
    source.type = type;
    source.frequency.value = 440 * 2 ** ((midi - 69) / 12);
    shape(source, at, length, level, to);
  }

  const bass = (midi, at, level = 0.4) => tone("triangle", midi, at, 0.42, level, bus);

  function vibe(midi, at) {
    tone("sine", midi, at, 1.8, 0.09, vibes);
    tone("sine", midi + 24, at, 0.35, 0.02, vibes); // the bright tap of the mallet
  }

  function brush(at, level) {
    const source = ctx.createBufferSource();
    const filter = ctx.createBiquadFilter();
    source.buffer = noise;
    filter.type = "highpass";
    filter.frequency.value = 6500;
    filter.connect(bus);
    shape(source, at, 0.1, level, filter);
  }

  // ---------- The tune ----------

  function play(at) {
    const bar = Math.floor(step / 8), eighth = step % 8, beat = eighth / 2;
    const onBeat = eighth % 2 === 0;
    if (mode === "calm") {
      if (beat === 0 || beat === 2) bass(BASS[bar][beat], at, 0.3);
      if (beat === 1 || beat === 3) brush(at, 0.05);
    } else {
      if (onBeat) bass(BASS[bar][beat], at);
      if (onBeat || eighth === 3 || eighth === 7 || mode === "urgent") brush(at, beat === 1 || beat === 3 ? 0.12 : 0.06);
    }
    if (mode === "urgent" && !onBeat) bass(BASS[bar][Math.floor(beat)] + 12, at, 0.16);
    if (eighth === CHORD_AT[bar]) CHORDS[bar].forEach((midi) => vibe(midi, at));
  }

  function schedule() {
    next = Math.max(next, ctx.currentTime); // after a stall, carry on instead of catching up
    while (next < ctx.currentTime + AHEAD) {
      play(next);
      next += (60 / TEMPO[mode]) * (step % 2 ? 0.38 : 0.62);
      step = (step + 1) % LOOP;
    }
  }

  function flourish(won) {
    const at = ctx.currentTime + 0.25; // after the notes already scheduled
    if (won) [62, 66, 69, 74, 78].forEach((midi, i) => vibe(midi, at + i * 0.13));
    else [65, 64, 63, 62, 56].forEach((midi, i) => vibe(midi, at + i * 0.28));
    bass(won ? 38 : 32, at + (won ? 0.52 : 1.12));
    step = 0;
    next = at + 3;
  }

  // ---------- On and off ----------

  function start() {
    if (!ctx) build();
    clearTimeout(sleep);
    clearInterval(timer);
    ctx.resume();
    bus?.disconnect(); // drops notes left over from before a pause
    bus = gain(0, limiter);
    bus.gain.setValueAtTime(0, ctx.currentTime);
    bus.gain.setTargetAtTime(1, ctx.currentTime, 0.1);
    vibes = gain(0.8, bus);
    tremolo.disconnect();
    tremolo.connect(vibes.gain);
    step = 0;
    next = ctx.currentTime + 0.1;
    timer = setInterval(schedule, 25);
  }

  function stop() {
    if (!ctx) return;
    clearInterval(timer);
    clearTimeout(sleep);
    bus.gain.setTargetAtTime(0, ctx.currentTime, 0.06);
    sleep = setTimeout(() => { bus.disconnect(); ctx.suspend(); }, 400);
  }

  button.addEventListener("click", () => {
    on = !playing();
    try { localStorage.setItem("sound", on ? "on" : "off"); } catch { /* not remembered */ }
    if (on) start();
    else stop();
    label();
  });

  // Browsers allow sound only after a click or key press, so a remembered "on" waits for the first one.
  function wake(event) {
    if (on && !playing() && event.target !== button) start();
  }
  document.addEventListener("click", wake, true);
  document.addEventListener("keydown", wake, true);

  document.addEventListener("visibilitychange", () => {
    if (!on || !ctx) return;
    if (document.hidden) stop();
    else start();
  });

  button.hidden = false;

  globalThis.Score = {
    // Called by the game each time it draws a screen.
    scene(name, status, urgent) {
      mode = name === "title" || name === "end" ? "calm" : urgent ? "urgent" : "chase";
      if (name === "end" && playing()) flourish(status === "won");
    },
  };
})();
