/* The optional background music, and the voices over it. The trio is synthesised with WebAudio, the rest are files. Off until the player turns it on. */
(function () {
  "use strict";

  if (!globalThis.AudioContext) return; // the button stays hidden

  const AHEAD = 0.2; // seconds scheduled in advance
  const LOOP = 128; // sixteen bars of swung eighth notes
  const TEMPO = { calm: 84, chase: 126, urgent: 152 }; // beats per minute
  // MIDI notes in D minor, one row per bar. The last bass note of a bar leads into the next bar.
  const BASS = [
    [38, 41, 45, 44], [43, 46, 43, 40], [39, 46, 43, 46], [45, 43, 40, 37], // Dm9, Gm9, Eb major 7, A7 flat 9
    [38, 41, 43, 45], [46, 45, 43, 41], [40, 43, 46, 44], [45, 49, 40, 42], // Dm9, Bb major 7, E half diminished, A7
    [43, 46, 50, 47], [48, 46, 43, 40], [41, 45, 48, 45], [46, 50, 45, 41], // Gm9, C13, F major 9, Bb major 7
    [40, 43, 46, 44], [45, 43, 40, 37], [38, 41, 45, 46], [45, 40, 43, 37], // E half diminished, A7, Dm9, A7
  ];
  const CHORDS = [
    [65, 69, 72, 76], [65, 69, 70, 74], [67, 70, 74], [61, 67, 70],
    [64, 65, 69, 72], [62, 65, 69, 72], [62, 67, 70], [67, 70, 73, 76],
    [65, 70, 74], [64, 69, 70, 74], [64, 67, 69, 72], [62, 65, 69, 74],
    [67, 70, 74], [67, 70, 73], [65, 69, 72, 76], [61, 67, 70],
  ];
  const CHORD_AT = [3, 0, 3, 6, 3, 3, 3, 0, 3, 6, 0, 3, 3, 3, 0, 6]; // the eighth note of each bar where its chord falls
  // Short answers on the vibraphone, as bar: { eighth note: MIDI note }.
  const LICKS = {
    1: { 4: 74, 6: 70, 7: 69 }, 5: { 5: 76, 6: 74 }, 7: { 4: 76, 5: 73, 7: 70 },
    9: { 2: 74, 3: 76, 5: 79 }, 11: { 5: 77, 6: 74, 7: 70 }, 14: { 3: 74, 5: 72, 6: 69 },
  };

  const MUSIC = "assets/music-"; // scripts/bundle.py empties this: the offline file has only the trio
  const VOICES = MUSIC.replace("music-", "voice-"); // from voices/record.py. Empty in the offline file as well
  const EDGE = 0.5; // seconds of the loop repeated before and after it in each file, so nobody hears where an MP3 starts or ends
  // What the panel offers. A track from files has its tune, and a second layer for when time is short, of the same length.
  const TRACKS = {
    title: { mood: "The title track", name: "On the Fly", about: "A ticking clock, a riff that will not let go, and a chase up to the arrest.", files: ["title", "title-hurry"], seconds: 88.2, level: 0.43 },
    trio: { mood: "Slow and smoky", name: "Jazz trio", about: "Bass, vibraphone and brushes. Faster when time is short." },
    noir: { mood: "Dark and hypnotic", name: "Synth noir", about: "Neon, wet streets and a lonely synthesizer.", files: ["noir", "noir-hurry"], seconds: 71.1, level: 0.32 },
    trumpet: { mood: "Slow and smoky", name: "Midnight trumpet", about: "Slow, dark jazz with a muted trumpet.", files: ["trumpet", "jazz-hurry"], seconds: 73.8, level: 0.36 },
    space: { mood: "Slow and smoky", name: "See you, space detective", about: "Slow, smooth jazz with a saxophone, under the stars.", files: ["space", "space-hurry"], seconds: 57.6, level: 0.33 },
    marine: { mood: "Slow and smoky", name: "Marine Drive, midnight", about: "Bombay noir by the sea, with a low saxophone, an electric guitar and congas.", files: ["marine", "marine-hurry"], seconds: 59.2, level: 0.33 },
    clock: { mood: "On the chase", name: "Ticking clock", about: "A thriller for an orchestra: a quiet search, and then a chase.", files: ["clock", "clock-hurry"], seconds: 47.32, level: 0.43 },
    heels: { mood: "On the chase", name: "On their heels", about: "A fast chase with double bass, bongos and brass.", files: ["heels", "heels-hurry"], seconds: 48.16, level: 0.43 },
    bombay: { mood: "On the chase", name: "Bombay 1974", about: "A chase from an old Hindi film: wah guitar, bongos, brass and racing violins.", files: ["bombay", "bombay-hurry"], seconds: 47.04, level: 0.43 },
    dreams: { mood: "Dark and hypnotic", name: "Vesper dreams", about: "Slow and hypnotic: five notes that circle, a voice and a far saxophone.", files: ["dreams", "dreams-hurry"], seconds: 72, level: 0.33 },
    personal: { mood: "Dark and hypnotic", name: "Nothing personal", about: "Vesper is on the hunt: slow steps, and then the beat drops.", files: ["personal", "personal-hurry"], seconds: 67.2, level: 0.46 },
  };
  const VOICE = 1; // how loud a voice is
  const LAYERS = { calm: [0.8, 0], chase: [1, 0.7], urgent: [1, 1.8] }; // how loud the tune and the second layer are

  const button = document.getElementById("sound");
  let on = false; // what the player wants. The browser may still be blocking it.
  try { on = localStorage.getItem("sound") === "on"; } catch { /* storage blocked: start with sound off */ }
  let music = true, voices = Boolean(VOICES); // the parts that the sound button turns on, never neither
  try {
    const heard = localStorage.getItem("heard"); // nothing means both
    if (VOICES && heard === "voices") music = false;
    if (heard === "music") voices = false;
  } catch { /* storage blocked: both */ }
  let mode = "calm";
  let track = null;
  try { track = localStorage.getItem("track"); } catch { /* storage blocked: the trio */ }
  let picked = MUSIC !== "" && Object.hasOwn(TRACKS, track); // the player's own choice, which no case changes
  if (!picked) track = "trio";
  let loaded = {}, failed = false; // the files of the last chosen track, and whether they could not be loaded
  let sources = [], layers = [], loudness = 0, turn = 0;
  let voice = null, spoken = 0; // the line that is heard now, and how many were asked for
  let screen; // the last one that the game drew
  let ctx, limiter, duck, basses, vibes, drums, tremolo, noise, echo, room, left, ring, bus, timer, sleep, step, next;

  const playing = () => on && ctx?.state === "running";

  function label() {
    button.setAttribute("aria-pressed", String(playing()));
    button.textContent = "Sound: " + (playing() ? "on" : "off");
    globalThis.Score?.onchange?.();
  }

  function gain(level, to) {
    const node = ctx.createGain();
    node.gain.value = level;
    node.connect(to);
    return node;
  }

  function panned(side, to) {
    const node = ctx.createStereoPanner();
    node.pan.value = side;
    node.connect(to);
    return node;
  }

  // Dull, fading noise: how a small room answers a clap.
  function smallRoom() {
    const length = Math.round(ctx.sampleRate * 1.2);
    const buffer = ctx.createBuffer(2, length, ctx.sampleRate);
    for (const side of [0, 1]) {
      const samples = buffer.getChannelData(side);
      let last = 0;
      for (let i = 0; i < length; i++) {
        last += 0.25 * (Math.random() * 2 - 1 - last);
        samples[i] = last * (1 - i / length) ** 4;
      }
    }
    return buffer;
  }

  function build() {
    ctx = new AudioContext();
    ctx.onstatechange = label;
    limiter = ctx.createDynamicsCompressor();
    limiter.threshold.value = -10;
    limiter.ratio.value = 4;
    limiter.connect(gain(0.5, ctx.destination));
    duck = gain(1, limiter); // all the music goes through it, so a voice can turn it down
    const wobble = ctx.createOscillator();
    wobble.frequency.value = 5;
    tremolo = ctx.createGain();
    tremolo.gain.value = 0.2;
    wobble.connect(tremolo);
    wobble.start();
    noise = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const samples = noise.getChannelData(0);
    for (let i = 0; i < samples.length; i++) samples[i] = Math.random() * 2 - 1;
    echo = smallRoom();
  }

  // ---------- Instruments ----------

  // Every note starts and ends at silence, so its edges do not click.
  function shape(source, at, length, level, to, attack = 0.005) {
    const envelope = gain(0, to);
    envelope.gain.setValueAtTime(0, at);
    envelope.gain.linearRampToValueAtTime(level, at + attack);
    envelope.gain.exponentialRampToValueAtTime(0.0001, at + length);
    source.connect(envelope);
    source.start(at, Math.random() * 0.7); // the offset matters only to noise: each hit uses a different piece
    source.stop(at + length + 0.02);
  }

  function tone(type, midi, at, length, level, to) {
    const source = ctx.createOscillator();
    source.type = type;
    source.frequency.value = 440 * 2 ** ((midi - 69) / 12);
    shape(source, at, length, level, to);
  }

  // A plucked string starts bright and quickly turns dull.
  function bass(midi, at, level = 0.4) {
    const body = ctx.createBiquadFilter();
    body.type = "lowpass";
    body.frequency.setValueAtTime(1200, at);
    body.frequency.exponentialRampToValueAtTime(260, at + 0.2);
    body.connect(basses);
    tone("triangle", midi, at, 0.6, level, body);
    tone("sawtooth", midi, at, 0.3, level * 0.3, body);
  }

  // A vibraphone bar rings at its own pitch, two octaves up, and briefly at about ten times its pitch.
  function vibe(midi, at, level = 0.09) {
    tone("sine", midi, at, 2.4, level, vibes);
    tone("sine", midi + 24, at, 0.6, level * 0.2, vibes);
    tone("sine", midi + 40, at, 0.06, level * 0.12, vibes);
  }

  // Beats two and four get a longer sweep of the brush, the others a tap.
  function brush(at, level, sweep) {
    const source = ctx.createBufferSource();
    const filter = ctx.createBiquadFilter();
    source.buffer = noise;
    filter.type = "bandpass";
    filter.frequency.value = (sweep ? 4200 : 6500) * human();
    filter.connect(drums);
    shape(source, at, sweep ? 0.22 : 0.09, level, filter, sweep ? 0.04 : 0.003);
  }

  // ---------- The tune ----------

  // No player hits every note equally hard, or exactly on time.
  const human = () => 0.85 + Math.random() * 0.3;
  const late = (at) => at + Math.random() * 0.012;

  function play(at) {
    const bar = Math.floor(step / 8), eighth = step % 8, beat = eighth / 2;
    const onBeat = eighth % 2 === 0, backbeat = beat === 1 || beat === 3;
    if (mode === "calm") {
      if (beat === 0 || beat === 2) bass(BASS[bar][beat], late(at), 0.3 * human());
      if (backbeat) brush(late(at), 0.1 * human(), true);
    } else {
      if (onBeat) bass(BASS[bar][beat], late(at), 0.4 * human());
      if (onBeat || eighth === 3 || eighth === 7 || mode === "urgent") brush(late(at), (backbeat ? 0.2 : 0.1) * human(), backbeat);
    }
    if (mode === "urgent" && !onBeat) bass(BASS[bar][Math.floor(beat)] + 12, late(at), 0.16 * human());
    if (eighth === CHORD_AT[bar]) CHORDS[bar].forEach((midi) => vibe(midi, late(at), 0.08 * human()));
    const answer = LICKS[bar]?.[eighth];
    if (answer) vibe(answer, late(at), 0.1 * human());
  }

  function schedule() {
    next = Math.max(next, ctx.currentTime); // after a stall, carry on instead of catching up
    while (next < ctx.currentTime + AHEAD) {
      play(next);
      next += (60 / TEMPO[mode]) * (step % 2 ? 0.38 : 0.62);
      step = (step + 1) % LOOP;
    }
  }

  // ---------- The tracks from files ----------

  /** The sounds of a track, or null if they cannot be had. Then the next try asks again. */
  function load(id) {
    if (loaded.id !== id) {
      const sounds = Promise.all(TRACKS[id].files.map(async (name) => {
        const answer = await fetch(MUSIC + name + ".mp3", { signal: AbortSignal.timeout(30_000) });
        if (!answer.ok) throw new Error(name);
        return ctx.decodeAudioData(await answer.arrayBuffer());
      })).catch(() => {
        if (loaded.id === id) loaded = {};
        return null;
      });
      loaded = { id, sounds };
    }
    return loaded.sounds;
  }

  function playFiles(sounds) {
    const at = ctx.currentTime + 0.1;
    loudness = TRACKS[track].level;
    layers = sounds.map(() => gain(0, bus));
    sources = sounds.map((sound, i) => {
      const source = ctx.createBufferSource();
      source.buffer = sound;
      source.loop = true;
      source.loopStart = EDGE;
      source.loopEnd = EDGE + TRACKS[track].seconds;
      source.connect(layers[i]);
      source.start(at, EDGE);
      return source;
    });
    mix(ctx.currentTime, 0.01);
  }

  function mix(at, speed = 0.8) {
    layers.forEach((layer, i) => layer.gain.setTargetAtTime(LAYERS[mode][i] * loudness, at, speed));
  }

  function silence() {
    clearInterval(timer);
    sources.forEach((source) => source.stop());
    sources = [];
    layers = [];
  }

  function flourish(won) {
    const at = ctx.currentTime + 0.25; // after the notes already scheduled
    ring.gain.setTargetAtTime(0, at - 0.1, 0.04); // chords still ringing would clash with the ending
    layers.forEach((layer) => layer.gain.setTargetAtTime(0, at - 0.1, 0.08)); // files wait as well
    mix(at + 3);
    freshVibes();
    if (won) [62, 66, 69, 74, 78].forEach((midi, i) => vibe(midi, at + i * 0.13));
    else [65, 64, 63, 62, 56].forEach((midi, i) => vibe(midi, at + i * 0.28));
    bass(won ? 38 : 32, at + (won ? 0.52 : 1.12));
    step = 0;
    next = at + 3;
  }

  // ---------- The voices ----------

  /** Ends the line that is heard, and one that is still loading. The music comes back. */
  function hush() {
    spoken++;
    if (!voice) return;
    voice.level.gain.setTargetAtTime(0, ctx.currentTime, 0.03);
    voice.source.stop(ctx.currentTime + 0.2);
    voice = null;
    duck.gain.setTargetAtTime(1, ctx.currentTime, 0.4);
  }

  /** Plays a recorded line, but only with the voices on. Whoever calls it also shows the words, so a line that does not load is no loss. */
  async function say(line) {
    hush();
    if (!voices || !on || !ctx || document.hidden) return;
    const mine = spoken;
    let sound;
    try {
      const answer = await fetch(VOICES + line + ".mp3", { signal: AbortSignal.timeout(5_000) }); // later than that it would be out of place
      if (!answer.ok) return;
      sound = await ctx.decodeAudioData(await answer.arrayBuffer());
    } catch { return; }
    if (mine !== spoken || !playing()) return;
    const level = gain(VOICE, limiter), source = ctx.createBufferSource();
    source.buffer = sound;
    source.connect(level);
    source.onended = () => { if (voice?.source === source) hush(); };
    voice = { source, level };
    duck.gain.setTargetAtTime(0.25, ctx.currentTime, 0.08);
    source.start(ctx.currentTime + 0.15); // when the music is already quieter
  }

  // ---------- On and off ----------

  function freshVibes() {
    ring = gain(1, left);
    vibes = gain(0.8, ring);
    tremolo.connect(vibes.gain);
  }

  function start() {
    if (!ctx) build();
    clearTimeout(sleep);
    ctx.resume(); // now, because browsers want it during the click
    if (!music) return stop(true);
    const mine = ++turn;
    if (track === "trio") begin();
    else load(track).then((sounds) => { // until then, what was playing goes on
      if (mine !== turn) return;
      failed = !sounds;
      begin(sounds);
      label();
    });
  }

  function begin(sounds) {
    silence();
    bus?.disconnect(); // drops notes left over from before a pause
    bus = gain(0, duck);
    bus.gain.setValueAtTime(0, ctx.currentTime);
    bus.gain.setTargetAtTime(1, ctx.currentTime, 0.1);
    if (room) room.buffer = null; // frees the old echo now, not at the next clean-up
    room = ctx.createConvolver();
    room.buffer = echo;
    room.connect(bus);
    basses = gain(0.75, bus);
    basses.connect(gain(0.05, room));
    left = panned(-0.3, bus);
    const right = panned(0.3, bus);
    left.connect(gain(0.35, room));
    right.connect(gain(0.2, room));
    drums = gain(1, right);
    tremolo.disconnect();
    freshVibes();
    step = 0;
    next = ctx.currentTime + 0.1;
    if (sounds) playFiles(sounds);
    else timer = setInterval(schedule, 25);
  }

  function stop(onlyMusic) {
    if (!ctx) return;
    if (!onlyMusic) hush();
    turn++; // a track that is still loading must not start any more
    clearInterval(timer);
    clearTimeout(sleep);
    bus?.gain.setTargetAtTime(0, ctx.currentTime, 0.06);
    sleep = setTimeout(() => { silence(); bus?.disconnect(); if (!onlyMusic) ctx.suspend(); }, 400);
  }

  function setSound(to) {
    on = to;
    try { localStorage.setItem("sound", on ? "on" : "off"); } catch { /* not remembered */ }
    if (on) start();
    else stop();
    label();
  }

  /** Turns one part on or off and leaves the other as it is. Without both, the sound is off, and its button brings back both. */
  function setParts(nextMusic, nextVoices) {
    const was = on && music;
    const any = nextMusic || nextVoices;
    music = nextMusic || !any;
    voices = Boolean(VOICES) && (nextVoices || !any);
    try { localStorage.setItem("heard", music && voices ? "both" : music ? "music" : "voices"); } catch { /* not remembered */ }
    if (!voices) hush();
    if (any && playing() && was === music) label(); // the music plays on, and does not start again
    else setSound(any);
  }
  const setMusic = (to) => setParts(to, on && voices);
  const setVoices = (to) => setParts(on && music, to);

  button.addEventListener("click", () => setSound(!playing()));

  // Browsers allow sound only after a click or key press, so a remembered "on" waits for the first one.
  function wake(event) {
    if (on && !playing() && event.target !== button && !event.target.closest?.("#panel")) start(); // the panel has a switch of its own
  }
  document.addEventListener("click", wake, true);
  document.addEventListener("keydown", wake, true);

  document.addEventListener("visibilitychange", () => {
    if (!on || !ctx) return;
    if (document.hidden) stop();
    else start();
  });

  button.hidden = false;
  // From another page of the game, so the music carries on. If the browser blocks it, wake() starts it.
  if (on && document.referrer.startsWith(location.origin + "/")) start();

  globalThis.Score = {
    tracks: MUSIC ? TRACKS : { trio: TRACKS.trio },
    /** The same as a list of [mood, tracks]. A track is [id, what is known about it]. */
    get moods() {
      const all = Object.entries(this.tracks);
      return [...new Set(all.map(([, { mood }]) => mood))].map((mood) => [mood, all.filter(([, one]) => one.mood === mood)]);
    },
    get track() { return track; },
    // What the player wants. Safari starts the sound a moment after the click, and a switch must not jump back until then.
    get music() { return on && music; },
    get voices() { return on && voices; },
    get playing() { return playing() && music; },
    speaks: Boolean(VOICES),
    get failed() { return failed; },
    setMusic,
    setVoices,
    /** Whoever chooses a track wants to hear it, so this also turns the music on. */
    choose(id) {
      track = id;
      picked = true;
      failed = false;
      try { localStorage.setItem("track", track); } catch { /* not remembered */ }
      if (on && music) start(); // another track, so from its beginning
      setMusic(true);
    },
    /** The track that fits a case, for players who never chose one. It is not remembered, and does not turn the music on. */
    suit(id = "trio") {
      if (!MUSIC || picked || track === id) return;
      track = id;
      failed = false;
      if (on && ctx && !document.hidden) start();
      label();
    },
    say,
    hush,
    // Called by the game each time it draws a screen.
    scene(name, status, urgent) {
      if (name !== screen) hush(); // a stop is drawn again after each question, and that is no reason to interrupt
      screen = name;
      mode = ["home", "mysteries", "shelf", "how", "privacy", "whats-new", "suspects", "flynn", "vesper", "why-nod", "postcards", "daily", "take-home", "tour", "title", "end"].includes(name) ? "calm" : urgent ? "urgent" : "chase";
      if (!playing() || !music || !bus) return;
      mix(ctx.currentTime);
      if (name === "end") flourish(status === "won");
    },
  };
})();
