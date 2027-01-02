/* Rules first (pure, no page access), drawing second. Loadable in Node through vm. */
(function () {
  "use strict";

  const DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];

  // ---------- Rules ----------

  function newGame(c, vesper = false) {
    return {
      city: 0,
      hours: 0,
      status: "playing", // playing | won | wrongWarrant | timeout | gaveUp
      warrant: null,
      vesper: vesper ? [] : null, // Vesper mode: what Vesper did at each stop, { city, kind, witness, beaten }. Otherwise null
      call: null, // the one call to the bureau: { city, witness, hours }, both as numbers
      accused: null, // the witness named as the liar, like in `asked`
      asked: [], // "cityId:witnessIndex"
      tried: [], // "cityId:flightTo", decoys only
      notes: [], // { city, role, says }
      trail: [{ name: c.cities[0].name, at: 0, wrong: false }],
    };
  }

  function clockText(c, hours) {
    const total = c.startHour * 60 + hours * unit(c);
    const day = DAYS[(DAYS.indexOf(c.startDay) + Math.floor(total / 1440)) % 7];
    const two = (n) => String(n).padStart(2, "0");
    return day + " " + two(Math.floor(total / 60) % 24) + ":" + two(total % 60);
  }

  function isNight(c, hours) {
    const hour = Math.floor((c.startHour * 60 + hours * unit(c)) / 60) % 24;
    return hour < 6 || hour >= 19;
  }

  // One "hour" in a case file is this many minutes. A chase inside one city uses fewer than 60.
  function unit(c) {
    return c.unitMinutes || 60;
  }

  function spanText(c, hours) {
    if (unit(c) === 60) return hours + (hours === 1 ? " hour" : " hours");
    const h = Math.floor((hours * unit(c)) / 60), m = (hours * unit(c)) % 60;
    return [h && h + " h", (m || !h) && m + " min"].filter(Boolean).join(" ");
  }

  function hoursLeft(c, s) {
    return c.hoursAllowed - s.hours;
  }

  // When the thief meets the buyer: time for the right route, everyone who saw the thief, and most questions about the way.
  // So it can always be reached, and never after asking everyone useful. Gossip at the last stop gives no time,
  // or skipping it would be enough. Late is no loss: the thief can still be caught.
  // In Vesper mode it moves: a rush brings it forward, and every move the player beats pushes it back a little.
  function meeting(c, s) {
    const moved = (s?.vesper ?? []).reduce((sum, move) => sum + (move.beaten ? WON_BACK : 0) - (move.kind === "rush" ? GRIP : 0), 0);
    const asking = (cities, saw) => cities.flatMap((city) => city.witnesses).filter((w) => (w.kind === "person") === saw)
      .reduce((sum, w) => sum + w.hours, 0);
    const travel = c.cities.slice(0, -1).reduce((sum, city, i) => sum + city.flights.find((f) => f.to === c.cities[i + 1].id).hours, 0);
    return moved + travel + asking(c.cities, true) + Math.floor(asking(c.cities.slice(0, -1), false) * 0.8);
  }

  function isLate(c, s) {
    return s.hours > meeting(c, s);
  }

  // ---------- Vesper mode ----------
  // Vesper is the buyer and answers how the player left the last stop, by these fixed rules. No AI, and no chance.
  // A move costs time or takes the phone away. It never touches a clue, a fact, a route or the deadline.

  const GRIP = 2; // hours, or steps of a chase inside one city, that a move costs
  const WON_BACK = 1; // of them, for leaving a stop by the right route at the first try

  /** What Vesper does at this stop, or undefined. */
  const vesperHere = (s) => s.vesper?.find((move) => move.city === s.city);

  /** What a question costs now: more, if Vesper got to this witness first. */
  function askHours(c, s, index, city = s.city) {
    const warned = s.vesper?.some((move) => move.city === city && move.kind === "hush" && move.witness === index);
    return c.cities[city].witnesses[index].hours + (warned ? GRIP : 0);
  }

  /** The least time that still leads to the buyer: the right way, everyone who saw the thief, and one who knows the way at each stop. */
  function leastLeft(c, s) {
    return c.cities.slice(s.city).reduce((sum, city, i) => {
      const next = c.cities[s.city + i + 1];
      const hours = (kind) => city.witnesses.filter((w) => (w.kind === "person") === (kind === "person")).map((w) => w.hours);
      return sum + hours("person").reduce((a, b) => a + b, 0) + (next ? city.flights.find((f) => f.to === next.id).hours + Math.min(...hours("place")) : 0);
    }, 0);
  }

  /** The move for the stop just reached. `before` is the chase as it was at the stop the player left. */
  function vesperMove(c, before, s) {
    const { witnesses } = c.cities[s.city];
    const lostWay = before.tried.some((key) => key.startsWith(c.cities[before.city].id + ":"));
    const askedAll = c.cities[before.city].witnesses.every((_, index) => wasAsked(c, before, index));
    if (lostWay && !s.call && witnesses.some((w) => w.points)) return { city: s.city, kind: "cut" };
    // A rush may never be what makes the player late, so it needs room.
    if (!askedAll && s.hours + leastLeft(c, s) + GRIP <= meeting(c, s)) return { city: s.city, kind: "rush" };
    const way = witnesses.map((w, index) => ({ ...w, index })).filter((w) => w.kind !== "person"); // never one who saw the thief: that could look like a hint at the liar
    return { city: s.city, kind: "hush", witness: way.reduce((a, b) => b.hours < a.hours ? b : a).index };
  }

  /** After the right route: the move at the stop left behind may be beaten, and then comes the next one. Not at the last stop, nor when the buyer has gone. */
  function vesperTurn(c, before, s) {
    if (!s.vesper || isLate(c, s)) return s;
    const clean = !before.tried.some((key) => key.startsWith(c.cities[before.city].id + ":"));
    const next = { ...s, vesper: s.vesper.map((move) => move.city === before.city ? { ...move, beaten: clean } : move) };
    return next.city === c.cities.length - 1 ? next : { ...next, vesper: [...next.vesper, vesperMove(c, before, next)] };
  }

  function isUrgent(c, s) {
    return hoursLeft(c, s) <= 24 || (!isLate(c, s) && meeting(c, s) - s.hours <= 12);
  }

  function spend(c, s, hours) {
    const used = Math.min(s.hours + hours, c.hoursAllowed);
    return { ...s, hours: used, status: used >= c.hoursAllowed ? "timeout" : s.status };
  }

  function wasAsked(c, s, index) {
    return s.asked.includes(c.cities[s.city].id + ":" + index);
  }

  function wasTried(c, s, to) {
    return s.tried.includes(c.cities[s.city].id + ":" + to);
  }

  function ask(c, s, index) {
    const city = c.cities[s.city];
    const witness = city.witnesses[index];
    if (s.status !== "playing" || !witness || wasAsked(c, s, index)) return s;
    return {
      ...spend(c, s, askHours(c, s, index)),
      asked: [...s.asked, city.id + ":" + index],
      notes: [...s.notes, { city: city.name, role: witness.role, says: witness.says }],
    };
  }

  const CALL = 2; // hours, or steps of a chase inside one city: as long as the quickest witness

  /** The witness whose clue the bureau can help with now, or -1. Only one the player has heard, and only if its fact rules out a route still open. */
  function helpable(c, s) {
    if (s.status !== "playing" || s.call || vesperHere(s)?.kind === "cut") return -1;
    return c.cities[s.city].witnesses.findIndex((w, index) => wasAsked(c, s, index) && w.points?.out.some((to) => !wasTried(c, s, to)));
  }

  function phone(c, s) {
    const witness = helpable(c, s);
    if (witness < 0) return s;
    const next = spend(c, s, CALL);
    return { ...next, call: { city: s.city, witness, hours: next.hours - s.hours } };
  }

  /** What the bureau said at this stop: the witness, and which fact to compare, counted as the board shows them. */
  function tipHere(c, s) {
    if (s.call?.city !== s.city) return null;
    const { role, points } = c.cities[s.city].witnesses[s.call.witness];
    return { role, line: factLines(c, s).indexOf(points.fact) };
  }

  function fly(c, s, to) {
    const city = c.cities[s.city];
    const flight = city.flights.find((f) => f.to === to);
    if (s.status !== "playing" || !flight || wasTried(c, s, to)) return s;
    const next = spend(c, s, flight.hours);
    if (next.status === "timeout") return next;
    const wrong = c.cities[s.city + 1].id !== to;
    const after = {
      ...next,
      city: wrong ? s.city : s.city + 1,
      tried: wrong ? [...s.tried, city.id + ":" + to] : s.tried,
      trail: [...s.trail, { name: flight.name, at: next.hours, wrong }],
    };
    return wrong ? after : vesperTurn(c, s, after);
  }

  // Decoy hours in the case file cover both ways. Showing them would make the right flight the odd one out.
  function oneWayHours(c, s, flight) {
    return flight.to === c.cities[s.city + 1].id ? flight.hours : Math.ceil(flight.hours / 2);
  }

  // The order of the facts at this stop, the same for all three routes.
  function factLines(c, s) {
    const first = [...c.cities[s.city].id].reduce((sum, letter) => sum + letter.charCodeAt(), s.city);
    return [0, 1, 2].map((n) => (first + n) % 3);
  }

  // The routes and facts as shown. In a case file the right route often comes first, and the fact without a clue last.
  function board(c, s) {
    const city = c.cities[s.city];
    const lines = factLines(c, s);
    return [...city.flights].sort((a, b) => a.name.localeCompare(b.name))
      .map((f) => ({ ...f, facts: f.facts && lines.flatMap((n) => f.facts[n] ?? []) }));
  }

  function setWarrant(c, s, id) {
    if (s.status !== "playing" || !c.suspects.some((p) => p.id === id)) return s;
    return { ...s, warrant: id };
  }

  function canArrest(c, s) {
    return s.status === "playing" && s.city === c.cities.length - 1;
  }

  function arrest(c, s) {
    if (!canArrest(c, s) || !s.warrant) return s;
    return { ...s, status: s.warrant === c.thief ? "won" : "wrongWarrant" };
  }

  function giveUp(s) {
    return s.status === "playing" ? { ...s, status: "gaveUp" } : s;
  }

  // Facts explain the clues about the next city, so a lost case shows only the legs already solved.
  function earnedFacts(c, s) {
    const solved = s.city === c.cities.length - 1 ? c.cities.length : s.city;
    return c.cities.slice(0, solved).flatMap((city) => city.learned);
  }

  // The stops the player really came to. A wrong turn is none, and neither is one they ran out of time on the way to.
  function reached(c, s) {
    return c.cities.slice(0, s.city + 1);
  }

  // A place name for a postcard: on one line or broken into two, whichever gives the larger letters.
  // `measure` gives the width of a line at 100 pixels. Accents need room above and below, so their letters are smaller.
  function lettering(name, width, measure) {
    const [one, two, spacing] = /\p{M}/u.test(name.normalize("NFD")) ? [250, 130, 1.2] : [326, 163, 0.96];
    const words = name.split(" ");
    return words.map((_, i) => [words.slice(0, i).join(" "), words.slice(i).join(" ")].filter(Boolean))
      .map((lines) => ({ lines, spacing, size: Math.min(lines.length > 1 ? two : one, 100 * width / Math.max(...lines.map(measure))) }))
      .reduce((a, b) => b.size > a.size ? b : a);
  }

  // Fixed texts, so they never hint at the thief or the liar. Older cases have no twist.
  const TWISTS = {
    classic: "The classic: every witness tells the truth. Match their clues to the suspect files.",
    late: "The late answer: more than one suspect fits until the very last stop. Ask about the thief there before you name anyone.",
    liar: "The liar: exactly one witness lies about the thief. All the others tell the truth, and nobody lies about places. " +
      "You can only catch the lie by comparing clues, so ask who saw the thief at every stop, the last one too. When you make the arrest, you can name the liar.",
  };

  // Everyone who told the player something about the thief, in the order they were asked.
  function heard(c, s) {
    return s.asked.map((key) => {
      const [id, index] = key.split(":");
      const city = c.cities.find((one) => one.id === id);
      return { key, city: city.name, ...city.witnesses[index] };
    }).filter((w) => w.kind === "person");
  }

  function accuse(c, s, key) {
    if (!canArrest(c, s) || !heard(c, s).some((w) => w.key === key)) return s;
    return { ...s, accused: key };
  }

  // What the player made of the liar, and never who it was: liarText() says that.
  function liarVerdict(c, s) {
    const liar = heard(c, s).find((w) => w.lie);
    if (liar && s.accused === liar.key) return "You caught the liar.";
    return [s.accused && "You accused an honest witness.",
      liar ? !s.accused && "You could not tell who lied." : "You never questioned the liar."].filter(Boolean).join(" ");
  }

  const RANKS = ["", "Detective", "Sharp detective", "Chief inspector"];

  // What a sharp detective still needs to become chief inspector
  function missing(c, s) {
    const caught = c.twist !== "liar" || heard(c, s).some((w) => w.lie && w.key === s.accused);
    return [s.tried.length && "take no wrong turn", !caught && "catch the liar"].filter(Boolean);
  }

  function rank(c, s) {
    if (s.status !== "won") return 0;
    if (isLate(c, s)) return 1;
    return missing(c, s).length ? 2 : 3;
  }

  // It may name no witness and no place, because the case can be played again.
  function rankHint(c, s) {
    return ["", "To become a sharp detective, get there before the buyer.",
      "To become chief inspector, " + ["beat the buyer again", ...missing(c, s)].join(", ").replace(/, (?!.*, )/, " and ") + ".",
      "There is no higher rank."][rank(c, s)];
  }

  // After a wrong arrest the thief stays a secret, so the case can be played again. Out of time or given up, so does the liar.
  function liarText(c, status) {
    const city = c.cities.find((one) => one.witnesses.some((w) => w.lie));
    if (!city || ["timeout", "gaveUp"].includes(status)) return "";
    const { role, trait, lie } = city.witnesses.find((w) => w.lie);
    const thief = c.suspects.find((p) => p.id === c.thief);
    return "Who lied? " + role[0].toUpperCase() + role.slice(1) + ", " + city.name + ". " + (status === "won"
      ? "Their clue about the thief's " + trait + " says " + lie + ". " + thief.name + "'s file says " + thief[trait] +
        ". Nobody fits every clue, and only " + thief.name + " fits all the others."
      : "What they said about the thief's " + trait + " was false. Nobody fits every clue, and only one suspect fits all the others.");
  }

  /** What the player heard that speaks against the arrested. Only their own clues, and never the lie, so it gives nothing new away. */
  function against(c, s) {
    const [arrested, thief] = [s.warrant, c.thief].map((id) => c.suspects.find((p) => p.id === id));
    return heard(c, s).filter((w) => !w.lie && arrested[w.trait] !== thief[w.trait])
      .map((w) => ({ ...w, file: arrested[w.trait] + (w.trait === "hair" ? " hair" : "") }));
  }

  /** Where the time of a chase went. `cut` is a trip that the deadline ended, right or wrong: the game does not say which. */
  function timeSpent(c, s) {
    const total = (keys, list) => keys.reduce((sum, key) => {
      const [id, what] = key.split(":");
      return sum + list(c.cities.find((city) => city.id === id), what).hours;
    }, 0);
    const wrong = total(s.tried, (city, to) => city.flights.find((f) => f.to === to));
    const right = c.cities.slice(0, s.city).reduce((sum, city, i) => sum + city.flights.find((f) => f.to === c.cities[i + 1].id).hours, 0);
    const asked = total(s.asked, (city, index) => ({ hours: askHours(c, s, Number(index), c.cities.indexOf(city)) }));
    const call = s.call?.hours ?? 0;
    const questions = Math.min(asked, s.hours - wrong - right - call); // the deadline can end a question too
    return { questions, call, wrong, right, cut: s.hours - wrong - right - call - questions };
  }

  /** The legs the player solved, with both clues about the place and why each other route was wrong. The rest stays a secret. */
  function solvedLegs(c, s) {
    return c.cities.slice(0, s.city).map((city, i) => ({
      from: city.name, to: c.cities[i + 1].name,
      clues: city.witnesses.filter((w) => w.kind === "place"),
      wrong: city.flights.filter((f) => f.to !== c.cities[i + 1].id && f.wrongLine),
    }));
  }

  /** How many places of a case were reached in a finished chase, from what the browser kept. A solved case counts as all of them. */
  function placesReached(c, kept, solved) {
    const all = c.cities.length;
    return solved ? all : Number.isInteger(kept) && kept > 0 ? Math.min(kept, all) : 0;
  }

  /** Whether every word typed is in the text. Capitals and accents do not matter. */
  function finds(text, typed) {
    // An accent becomes a sign of its own, which is dropped. These three letters have none to drop, and phones type a curly apostrophe.
    const plain = (words) => words.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replace(/[łøı’]/g, (letter) => ({ ł: "l", ø: "o", ı: "i", "’": "'" })[letter]);
    return plain(typed).split(/\s+/).every((word) => plain(text).includes(word));
  }

  // The shelves of "All mysteries", picked by hand: the best shelf first, and on it the best story first.
  // A story that is on none of them waits on the last shelf. An id without a story is left out.
  const SHELVES = [
    ["Start here", "Three good first chases around the world. Every witness tells the truth.", [
      "london", "lisbon",
      "e8de8a69-6f50-4121-ba20-45bb62d8ec23", // The Velvet Metronome
    ]],
    ["Inspired by real thefts", "Each began with a theft that really happened, over 100 years ago. Win to read the true story.", [
      "c2cdfd99-2540-4ccc-b9f9-36d63caf9e8e", // The Undercroft Pearl Thimble
      "7c31116d-1032-4cd8-a4e2-54739753447d", // The Empty Hook Study
      "25d9be9f-306c-4243-8b1a-e5db4f556b87", // The Tollhouse Garnet
      "b025d183-5bcb-4891-982a-3c1b1a6d9de0", // The Worn Copper Panel
      "4f1c83a5-bec2-4419-981d-7a7aa300682c", // The Wobbleton Spoon Trophy
    ]],
    ["One day in Mumbai", "One city, five stops, and a thief who knows the trains.", [
      "010dc617-74a2-47e5-8e08-9434d75a7df5", // The Lamplight Harmonium
      "c8a52570-0118-4d7b-9eab-5a87290c8467", // The Ninefold Tanpura Affair
      "b0a24465-b05b-5dab-92af-b1f5ea6563ae", // The Thirteenth Chutney
      "c4d70e72-b177-4a5e-a8e9-5a8dfa25b066", // The Monsoon Barometer
      "24358577-a8ce-4de6-9980-c898c9a1debb", // The Lantern Over Sion Lane
      "fade0d45-a618-43b1-b105-0003fd7da87e", // The Brass Ghost of Ballard Pier
      "4269503c-b1ec-515a-bd49-5c5ab40ee73b", // The First Whistle to Thane
      "c613561b-d46a-46d9-9b26-32b8a8598707", // The Case of the Chowpatty Sitar Bell
      "a1e58c1d-092f-4e1b-ba38-be2c964f8795", // The Case of the Dadar Shed Ticket Punch
      "45f4d4a3-ea6c-470d-97ed-a863001a7939", // The Case of the Sealed Kulfi Recipe
      "2bad7808-dc52-4e95-bf09-86f0d1b66dc3", // The Case of the Amber Lantern Tear
    ]],
    ["Odd things to steal", "A soup, a recipe, a spindle and a tortoise. The buyers have questions too.", [
      "c9d02937-25fd-4c1b-9b15-51d2233ffe78", // The Sealed Tamarind Broth
      "81dc5d24-d772-40e1-97b2-2df2f04970ab", // The Frostmoss Recipe
      "68e78a6e-dd94-4cc1-a792-eb4fee6cf3fb", // The Hollow Moonstone Spindle
      "1798374116488", // The Ember Tortoise
    ]],
    ["One day in Berlin", "One city, five stops. Bring a ticket.", [
      "bb628a17-c43b-405f-8bae-8eec09f38465", // The Case of the Marzipan Ledger
      "98c1e6ca-62e1-45e9-8f83-0f5acef2dafc", // The Tin Cuckoo Caper
      "1a44f41d-bb75-4656-9d42-b0a500dae4c0", // The Gramophone Lark Affair
      "d4b81370-7071-4ed3-a6ae-e1ed44d790ea", // The Case of the Pallasstrasse Glockenspiel
      "fc3b8f0b-b34f-463d-a013-b1f1ed39848c", // The Case of the Spreewald Moonbrooch
      "b8b2da25-8871-4729-bada-494fa85b7ef3", // The Case of the Gaslit Heron Study
      "b4778b5a-1645-4ca4-8570-7db1b44fb622", // The Case of the Kreuzberg Cinnamon Dumpling Recipe
    ]],
    ["The missing orchestra", "One instrument. Nobody has offered to play it.", [
      "1d829d49-3581-4dab-93aa-2335411e61e0", // The Ashwood Mbira
    ]],
    ["Jewels and paintings", "The classics. Small, valuable and gone.", [
      "fac9dbe4-c326-455e-ac14-94e992bb5d06", // The Wattle Lark Brooch
      "a6b75ed3-a5cd-4a99-becf-a0f964db2a36", // The Sunken Bell Locket
      "36743a21-fa6d-4743-84ee-9e78e8c15a78", // The Ferrous Starling
      "2877a55c-b39e-40bf-8ad4-76b553a1e27d", // The Harbour Lantern
    ]],
    ["Nowhere on Earth", "Real places, real facts, no breathable air.", [
      "de6520aa-f2ae-4c44-bf07-cd49273aa11c", // The Starlight Bell
    ]],
    ["Explore more mysteries", "More chases, for when the others are solved.", [
      "2a8d6c3e-7237-4113-9219-ca9e553e0dba", // The Salt Meadow Gouache
      "be8f2d78-fce3-4b87-8fe1-7702b0ccd692", // The Case of the Foghorn Zither of Mahim Creek
      "1dbead2e-31f2-4b27-a573-c8308ed163a3", // The Halcyon Locket
      "9314053b-211d-4f26-899f-dc2f4efa663a", // The Pneumatic Owl Affair
      "b6424e9c-999f-4aec-a2e0-50c6148f8f06", // The Tidewater Sextant
      "1f2615a0-2b84-4696-ade4-b782d83de015", // The Weeping Orchard Triptych
      "6dc605eb-9449-4cd5-8424-3458414babd1", // The Brine Theorbo of Mata Hill
      "1798369295620", // The Case of the Glass Astrolabe
      "588e7925-4fe2-443d-ad54-dc95eb0683a3", // The Sealed Honeycake Recipe of Marrow Alley
      "aaae5e5d-236a-4625-b6a5-28aa205d3190", // The Saffron Pearl of Kettle Lane
      "e26740e3-bbd6-4b98-ac00-c365103ad132", // The Cloudberry Harp of Stern Lane
      "e8fe014d-8c2b-42a9-bc6f-b976b2f2b895", // The Tallowwood Charango Trail
      "d5d610d4-735e-49a4-a211-eb8933333610", // The Saltmarsh Concertina of Ruby Bend
      "1db5253b-f89b-44c9-ad4f-d6a497fa3c48", // The Tidal Opal Brooch of Pampa Row
      "b2b1a2f1-97f2-4a0a-8b4c-7087ca1e3d25", // The Glasswind Serpentine Affair
      "f1772cfe-53f0-4f84-872a-091fa813de04", // The Mopane Honeycomb Hunt
      "e842b762-300c-488f-a422-3b9b3a769841", // The Tern-Light Tideline
    ]],
  ];

  /** The picture a mystery is known by. The older ones have no cover of their own and show their first place. */
  const coverOf = (one) => one.cover || one.cities[0].id;
  const keyOf = (one) => String(one.id || one.cities[0].id);
  const madeAt = (one) => Number(one.made || one.id) || 0; // the first cases used their time as id, the built-in ones have none

  /** The address of a shelf, such as one-day-in-mumbai. The server knows them too: SHELVES in onthefly/web/pages.py. */
  const shelfPage = (name) => name.toLowerCase().replaceAll(" ", "-");

  /** The cases on their shelves, without the empty ones: { name, line, page, cases }. The last shelf has no page: what stands on it changes. */
  function shelve(cases) {
    const known = SHELVES.flatMap(([, , ids]) => ids);
    const fresh = cases.filter((one) => !known.includes(keyOf(one))).sort((a, b) => madeAt(b) - madeAt(a));
    return [
      ...SHELVES.map(([name, line, ids]) => ({ name, line, page: shelfPage(name), cases: ids.flatMap((id) => cases.filter((one) => keyOf(one) === id)) })),
      { name: "Fresh from nod", line: "Newly written, and not on a shelf of their own yet.", cases: fresh },
    ].filter((shelf) => shelf.cases.length);
  }

  /** The case to play after this one: along its shelf, then the next shelves, then from the start. */
  function nextCase(cases, now, isSolved) {
    const all = shelve(cases).flatMap((shelf) => shelf.cases);
    const at = all.indexOf(now); // -1 for a private case, which starts at the first shelf
    return [...all.slice(at + 1), ...all.slice(0, Math.max(at, 0))].find((one) => !isSolved(one));
  }

  /** The next case with this suspect in it, in the same order. Whether they did it there is never looked at, or the choice would tell. */
  const familiarCase = (cases, now, isSolved, id) => nextCase(cases, now, (one) => isSolved(one) || !one.suspects.some((other) => other.id === id));

  // The daily mystery: one public case for each day, the same for everyone. The first is for FIRST_DAY, and after the last the list
  // starts again. Picked by hand, so two days in a row never come from one shelf. A new case goes to the end: anywhere else, or
  // after the first round, it moves the days to other cases. An id without a story is skipped.
  const FIRST_DAY = Date.UTC(2027, 0, 1) / 864e5;
  const DAILY = [
    "010dc617-74a2-47e5-8e08-9434d75a7df5", // The Lamplight Harmonium
    "lisbon",
    "b6424e9c-999f-4aec-a2e0-50c6148f8f06", // The Tidewater Sextant
    "98c1e6ca-62e1-45e9-8f83-0f5acef2dafc", // The Tin Cuckoo Caper
    "1f2615a0-2b84-4696-ade4-b782d83de015", // The Weeping Orchard Triptych
    "c8a52570-0118-4d7b-9eab-5a87290c8467", // The Ninefold Tanpura Affair
    "6dc605eb-9449-4cd5-8424-3458414babd1", // The Brine Theorbo of Mata Hill
    "e8de8a69-6f50-4121-ba20-45bb62d8ec23", // The Velvet Metronome
    "b0a24465-b05b-5dab-92af-b1f5ea6563ae", // The Thirteenth Chutney
    "c9d02937-25fd-4c1b-9b15-51d2233ffe78", // The Sealed Tamarind Broth
    "1a44f41d-bb75-4656-9d42-b0a500dae4c0", // The Gramophone Lark Affair
    "c4d70e72-b177-4a5e-a8e9-5a8dfa25b066", // The Monsoon Barometer
    "1d829d49-3581-4dab-93aa-2335411e61e0", // The Ashwood Mbira
    "london",
    "24358577-a8ce-4de6-9980-c898c9a1debb", // The Lantern Over Sion Lane
    "1798374116488", // The Ember Tortoise
    "fac9dbe4-c326-455e-ac14-94e992bb5d06", // The Wattle Lark Brooch
    "fade0d45-a618-43b1-b105-0003fd7da87e", // The Brass Ghost of Ballard Pier
    "81dc5d24-d772-40e1-97b2-2df2f04970ab", // The Frostmoss Recipe
    "9314053b-211d-4f26-899f-dc2f4efa663a", // The Pneumatic Owl Affair
    "a6b75ed3-a5cd-4a99-becf-a0f964db2a36", // The Sunken Bell Locket
    "1798369295620", // The Case of the Glass Astrolabe
    "4269503c-b1ec-515a-bd49-5c5ab40ee73b", // The First Whistle to Thane
    "aaae5e5d-236a-4625-b6a5-28aa205d3190", // The Saffron Pearl of Kettle Lane
    "36743a21-fa6d-4743-84ee-9e78e8c15a78", // The Ferrous Starling
    "e26740e3-bbd6-4b98-ac00-c365103ad132", // The Cloudberry Harp of Stern Lane
    "45f4d4a3-ea6c-470d-97ed-a863001a7939", // The Case of the Sealed Kulfi Recipe
    "b2b1a2f1-97f2-4a0a-8b4c-7087ca1e3d25", // The Glasswind Serpentine Affair
    "68e78a6e-dd94-4cc1-a792-eb4fee6cf3fb", // The Hollow Moonstone Spindle
    "e842b762-300c-488f-a422-3b9b3a769841", // The Tern-Light Tideline
    "2877a55c-b39e-40bf-8ad4-76b553a1e27d", // The Harbour Lantern
    "d5d610d4-735e-49a4-a211-eb8933333610", // The Saltmarsh Concertina of Ruby Bend
    "2bad7808-dc52-4e95-bf09-86f0d1b66dc3", // The Case of the Amber Lantern Tear
    "f1772cfe-53f0-4f84-872a-091fa813de04", // The Mopane Honeycomb Hunt
    "c2cdfd99-2540-4ccc-b9f9-36d63caf9e8e", // The Undercroft Pearl Thimble
    "e8fe014d-8c2b-42a9-bc6f-b976b2f2b895", // The Tallowwood Charango Trail
    "c613561b-d46a-46d9-9b26-32b8a8598707", // The Case of the Chowpatty Sitar Bell
    "7c31116d-1032-4cd8-a4e2-54739753447d", // The Empty Hook Study
    "1db5253b-f89b-44c9-ad4f-d6a497fa3c48", // The Tidal Opal Brooch of Pampa Row
    "25d9be9f-306c-4243-8b1a-e5db4f556b87", // The Tollhouse Garnet
    "d4b81370-7071-4ed3-a6ae-e1ed44d790ea", // The Case of the Pallasstrasse Glockenspiel
    "588e7925-4fe2-443d-ad54-dc95eb0683a3", // The Sealed Honeycake Recipe of Marrow Alley
    "bb628a17-c43b-405f-8bae-8eec09f38465", // The Case of the Marzipan Ledger
    "1dbead2e-31f2-4b27-a573-c8308ed163a3", // The Halcyon Locket
    "b8b2da25-8871-4729-bada-494fa85b7ef3", // The Case of the Gaslit Heron Study
    "2a8d6c3e-7237-4113-9219-ca9e553e0dba", // The Salt Meadow Gouache
    "fc3b8f0b-b34f-463d-a013-b1f1ed39848c", // The Case of the Spreewald Moonbrooch
    "a1e58c1d-092f-4e1b-ba38-be2c964f8795", // The Case of the Dadar Shed Ticket Punch
    "4f1c83a5-bec2-4419-981d-7a7aa300682c", // The Wobbleton Spoon Trophy
    "b4778b5a-1645-4ca4-8570-7db1b44fb622", // The Case of the Kreuzberg Cinnamon Dumpling Recipe
    "de6520aa-f2ae-4c44-bf07-cd49273aa11c", // The Starlight Bell
    "b025d183-5bcb-4891-982a-3c1b1a6d9de0", // The Worn Copper Panel
    "be8f2d78-fce3-4b87-8fe1-7702b0ccd692", // The Case of the Foghorn Zither of Mahim Creek
  ];

  /** The number of a day in the player's own calendar, so that a new mystery comes at their midnight. */
  const dayOf = (date) => Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()) / 864e5;
  const dayText = (day) => new Date(day * 864e5).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });

  function dailyCase(cases, day) {
    const all = DAILY.length;
    const from = (((day - FIRST_DAY) % all) + all) % all; // also for a clock that is behind
    return [...DAILY.slice(from), ...DAILY.slice(0, from)].map((id) => cases.find((one) => keyOf(one) === id)).find(Boolean);
  }

  /** A finished chase as one mark for each stop. The last is for the arrest. It names no place and no suspect. */
  function marksOf(c, s) {
    const legs = c.cities.slice(0, -1).map((city, i) => i >= s.city ? "never" : s.tried.some((key) => key.startsWith(city.id + ":")) ? "detour" : "right");
    return [...legs, s.status === "won" ? (isLate(c, s) ? "detour" : "right") : s.status === "wrongWarrant" ? "wrong" : "never"];
  }

  /** What to keep of the daily mystery after this chase. The first finished one of a day counts, so a later one changes nothing. */
  function dailyResult(c, s, day, last) {
    if (last?.day >= day) return last;
    const got = rank(c, s);
    return { day, marks: marksOf(c, s), rank: got, streak: got ? (last?.day === day - 1 ? last.streak : 0) + 1 : 0 };
  }

  /** The result in words. */
  function dailyWords({ marks, rank: got, streak }) {
    const detours = marks.slice(0, -1).filter((mark) => mark === "detour").length;
    return [
      { right: "Thief and buyer caught", detour: "Thief caught, buyer gone", wrong: "Wrong name on the warrant", never: "The thief got away" }[marks.at(-1)],
      detours ? detours + (detours === 1 ? " stop" : " stops") + " with a wrong turn" : "no wrong turn",
    ].join(", ") + "." + (got ? " " + RANKS[got] + "." : "") + (streak > 1 ? " " + streak + " days in a row." : "");
  }

  const SQUARES = { right: "\u{1F7E9}", detour: "\u{1F7E8}", wrong: "\u{1F7E5}", never: "\u2B1B" };
  const dailyText = (c, result) => "Daily mystery, " + dayText(result.day) + "\n" + c.title + "\n" +
    result.marks.map((mark) => SQUARES[mark]).join("") + "\n" + dailyWords(result) + (result.rank === 3 ? " Can you match it?" : " Can you beat it?");

  /** A short code for what a chase is about. It changes with the clues, the routes, the suspects or the times. */
  function printOf(c) {
    const text = JSON.stringify([c.cities, c.suspects, c.thief, c.twist, c.startDay, c.startHour, c.hoursAllowed, unit(c)]);
    return [...text].reduce((code, letter) => (Math.imul(code, 31) + letter.codePointAt(0)) | 0, 0);
  }

  const keep = (c, s) => ({ case: keyOf(c), print: printOf(c), state: s });

  /** The kept chase, if it belongs to this case, is not over and the story has not changed since. Otherwise null. */
  function resume(c, kept) {
    if (kept?.case !== keyOf(c) || kept.print !== printOf(c) || kept.state?.status !== "playing") return null;
    return { ...newGame(c), ...kept.state }; // a newer version of the game may know more than the one that kept it
  }

  globalThis.Game = {
    keep, resume, newGame, GRIP, WON_BACK, vesperHere, askHours, leastLeft, clockText, isNight, spanText, hoursLeft, meeting, isLate, isUrgent, wasAsked, wasTried, ask, CALL, helpable, phone, tipHere, fly, oneWayHours, board, setWarrant, canArrest, arrest, giveUp, earnedFacts, reached, lettering, TWISTS, heard, accuse, liarVerdict, liarText, against, timeSpent, solvedLegs, RANKS, rank, rankHint, finds, placesReached, SHELVES, shelve, nextCase, familiarCase, DAILY, FIRST_DAY, dayOf, dailyCase, dailyResult, dailyWords, dailyText,
  };

  if (typeof document === "undefined") return;

  // ---------- Drawing ----------

  const app = document.getElementById("app");
  const files = document.getElementById("files");
  const help = document.getElementById("help");
  const live = document.getElementById("live");
  const news = document.getElementById("news");
  const CASES = globalThis.CASES || [globalThis.CASE];
  // The cities on the home page: the case's id, or its first stop when it has none. London is left out: nod did not write it.
  // `at` is the part of the picture that stays in view when the sides are cut off.
  // `sunset` and `night` are the two pictures at 20 by 20 pixels, as WebP in base64. They show until the real ones are here.
  // A city without that pair shows the picture of its first stop in both modes: `city`, at 30 by 20 pixels.
  const HERO = [
    { id: "9314053b-211d-4f26-899f-dc2f4efa663a", name: "Berlin", art: "berlin", at: "50%",
      sunset: "UklGRsYAAABXRUJQVlA4ILoAAABwBgCdASoUABQAPp1Em0qlo6IhqAqosBOJbACdMoR/gPh0O+l1AACzZTzHdAt+HaI0sakazH+8YbqjKgAA/soKkHz4ucjthExD8TRXImFfUXKnu09drTnDXfMXSOzNee9coTv5ZRZ0Gm7lVlfDd9NOM94rrPdHSzAwVb7G8XgXzJIRhG2/NBCxPuGrbgDp9BZTAo1kPYRIrOVhi6D32iAhJ9RLi2GG5zgdqtPZ9Nqj+LTRX4PHxaMgAAA=",
      night: "UklGRoIAAABXRUJQVlA4IHYAAAAwBQCdASoUABQAPok4lUglI6IhN+gAoBEJZgCdMoSAIHgE6AHOuwq8xHecG0Hy27mAAAD+8VKb6Tat6hjS/ckWAH477fjScPjbGLcUNJoheSt590TnM0jEobs3vIDSSmXNAiLstsHeCJndNym2jZzQApk8oAAA" },
    { id: "010dc617-74a2-47e5-8e08-9434d75a7df5", name: "Mumbai", art: "mumbai", at: "60%",
      sunset: "UklGRrIAAABXRUJQVlA4IKYAAADwBQCdASoUABQAPp1Em0qlo6IhqAqosBOJagCdMoRwMIHz6DAbcsA4zHFdswjpwVdE68E95lXZkAD+4as0bAzozND1zYKtTxRz9Dvqh5xCCxLgDVf4rW1++8gUSgL3JRvd51Q6Dm+p8oJvNKxuOQUNyqc/4nHjo5ZPljDnutsZPr65l1aCKEflVq6RnnM8LEISmwK14rhl5BXUbAw3QBEAJVDB6wAA",
      night: "UklGRpoAAABXRUJQVlA4II4AAAAwBgCdASoUABQAPp08nEgloyMhMBgMALATiWIAnTKEcDDTtgGSAAKHZz+F2XgVwBMCqNRqhvUSun5AAP7usWMe9J3lTa0K5eCnywkR3yL0DFz4S0TUQkLdRCYd8KJyhIMKttqxNkVdjFJI0bnJjFisIsPjcHbFRmbtfWEWYRE0r9lrAqw3wJVDoEP24YAA" },
    { id: "2a8d6c3e-7237-4113-9219-ca9e553e0dba", name: "San Francisco", art: "sanfrancisco", at: "50%",
      city: "UklGRkYBAABXRUJQVlA4IDoBAADwBgCdASoeABQAPtFUokuoJKMhsAgBABoJbACdMoR1ZoHhJaaTAgfXOest167d4Du3M8SPpsfuPkzYX//S3IBAAOhf39OWkBvNZ9JyHe6Xc6YcUi1R9wJ3N1AAEl46S3oQIojodG7jhiWRxq7hvBwGtRJKjIj1jVgvTy4fjAGNDcCjBLFWvnnU9ghtUh0z99wyZuoKUje/OivDyl1evuiMqy9atI9T/KLHmciz5O1Ob2wzoNXOniEEuLEbOShIQqbA21IcbM3Oje+bNp7ue/AFuxWnShPN8Cux/+YZgjnbYRyUyb8auYmk9nCeGE+Qrf/wHqAz1wv/CREgu04VtfMbyDVCIqYPgxNWCZ77NETHh/RSpbFkDFXGQ5+ipwJyfbdUw3Hp268SRorzMa4M6OdQb67iBNyBmEQAAA==" },
    { id: "a6b75ed3-a5cd-4a99-becf-a0f964db2a36", name: "Rio de Janeiro", art: "riodejaneiro", at: "60%",
      city: "UklGRgoBAABXRUJQVlA4IP4AAACQBQCdASoeABQAPtFWpEuoJKOhsAgBABoJbACdMzB2cxoAFM39ZqjWHCFuG0deIRaLa8zUAAD+6uz5DTWgOo8HDjz+42++rrBlrUjBo250Fx8kPboD2PdT5LcvopdmFjO//OsfEmG/B2HWItCTLaWMJ78G3R/D213PEpjIAUSR9rOlig9itjS4Zlz6TXT8QhOcdFfPi3HdPYiBpyoVfAPkNd8P/zn8Ry9mFKfj8WXEgRlD6x6GEF/94pdBakGSb4DQKgAY3IQGKMs/Fwu1S8TbU3EyOh4RT8RpQzxQ3ZBbbJl5K8E+M9VGv5eCWsloQXs7B5DPE1mxGABqYiwAAA==" },
    { id: "lisbon", name: "Lisbon", art: "lisbon", at: "60%",
      sunset: "UklGRrIAAABXRUJQVlA4IKYAAADQBQCdASoUABQAPp1GnUslo6KhqAgAsBOJagCdMoS1AaA6oAKGkYk2+mshpjLOktriwvgNnbaAAPzXx6rp3y4aHrR9d5PHGfiGcN1aMf7LmV+hZ907ZpWItUjvjbi5B2riwML5OMPC2f+dQD6rgSNpMYNxe5r0RHlxXRAaFd9RzV7lVgCjdYnwajuOZfNvZxxTXlD/bi47s5E+yDLwlpVviMJOAAAA",
      night: "UklGRpgAAABXRUJQVlA4IIwAAABQBQCdASoUABQAPp1AmEglpCIhMBgMALATiWMAnTKEdUATAkF0O3dCy6j7x6ZWxX2L1gAA/nkiqHVDQ2N/EZN/v/TMluR1UtDdbSWAdPrRVQQ4rQJSHR2gvONZj4V7Z07UZgBh3Tx2/EbagMhsIdUfepiTdzI/gDOrUWw0S1rJEICJgMSmgJ6ltk4AAA==" },
    { id: "6dc605eb-9449-4cd5-8424-3458414babd1", name: "Sydney", art: "sydney", at: "50%",
      city: "UklGRiQBAABXRUJQVlA4IBgBAACQBgCdASoeABQAPtFUo0uoJKMhsAgBABoJbACdMoMu0aFeAc9u2wDdAHNlQ6W5hGrmKKqoTDmDBL9SXed8AMtPuwTcFbsXFI6xFCpniQwJqcx4t1DqblGnwhIDpedcGQwng4qkyTUFJG+P+TAPusSAhgHwcnvZhRQSSXIwtcDj11hEcKzNaXhf+dGWLRnlFwmzeEO/KWoB++3eQPtNaO5T/g3D7oVvWDY22WqjJNa+h5TFM1xvY9Mx0p/GvOGeGMNaDr8U57XfRF0g0bV3IAq/olx8+Us5lFpuWzAd29oTjqFw7XU4amFN+XMKxuLGydjUD0YDMu/QXkAn2IM5LlIrfyd3IBtF2tBepPgvok697iBOp8l7AAAA" },
    { id: "1798369295620", name: "Seville", art: "seville", at: "50%",
      sunset: "UklGRrAAAABXRUJQVlA4IKQAAACwBQCdASoUABQAPpE6mkglo6KhMAwAsBIJbACdMtVBCLb2zMaQN8579XQlKu09qbamRuQHv4AA/vTrUV02lmbaITMuvXwrUKIRkWzVELSwP/hElXRHZYaMG/PsYZpQ9GvrYbKiGCw6d13Ovdm8VINHqIuX3g0wGuPyRbfryCJKeUWcKV4SaUWjQOmvYJD3tMy35+E7H7961dAp/Ky/y1zgphAAAA==",
      night: "UklGRrwAAABXRUJQVlA4ILAAAACQBQCdASoUABQAPp1Cn0mlo6MhKAqosBOJZgCdMoR1Z9ABqhLDmY2qU/UJvsPEAzSp5KxLAAD+8a8eSr84SAqo1YiHC/UoFLlO5L6dAuxIBVcfxaUlRPRE+QMyIKJFP6yYu8S7SIiDCxYY/+y/AASrtf1gbrSL2vRBuVmDl8eTUs1oFbIlGbShhxYmAiDS5xcdvocswDhYGuP7UyKhY3G+MB3uJubnprBeHFdxeaQAAA==" },
    { id: "68e78a6e-dd94-4cc1-a792-eb4fee6cf3fb", name: "Lagos", art: "lagos", at: "50%",
      city: "UklGRuAAAABXRUJQVlA4INQAAACQBQCdASoeABQAPtFaqE4oJKQiKAqpABoJbAC7IIrIBtnQDJYlKeYDFWGXJYf4aju1iLlBgAD0TP98YT06bZu64OfLm5fAUNCB1c8Aj+AG91U7Kn0KKdeGiY1rGaPNkMabtGEOyaehDysY23taztiTv1aylx5YrwfSiIDuygRRjxZbFq4Bh8pkpBO1V5WwALhdN2+5w7sWAqaVPTTAaQ5UAQZ7H+zt79J6eljRJPlZfVkSt2Yo18SJnffAV1iQERS/GZmyFNaFSc11bJMm6CetAAAAAA==" },
    { id: "1798374116488", name: "Hobart", art: "hobart", at: "60%",
      sunset: "UklGRrQAAABXRUJQVlA4IKgAAAAwBgCdASoUABQAPp0+nEmloyKhMBgIALATiWoAnTKEf4egb3e2AA6pDBlBWZU1PgxipUSL44Ohki/gAP0BawTE8K4AlN7ABEKeXP1+owpbOCZU4jFS9d9z72vmzuU/FBegOa5LjXeOKaif/Zdsw7edCJmBLfmzP9sjqsv3COCODYFZ8wgIDHWCldXGJayNVdQKzl04i59L+6QVsBzQV/8OJ/XxKss3QAA=",
      night: "UklGRqgAAABXRUJQVlA4IJwAAAAwBQCdASoUABQAPp0+mUgloyKhMAgAsBOJagCxHoR1QCWMShoNJubBffR0MrsZJ3qU6AD+9Xv289BizbBicHPnUfaZORvjOvpoxrE/XdmRlT9MF6krwUwQH3BCm1Y9lunoXfXVqXODHdmzLvjLuN9T58xk7qgbH3wNBUxlJ2UZlI7ekOz8iqZLiKibMe+/Uus7hHRMAjSqEHJ9AAA=" },
    { id: "b6424e9c-999f-4aec-a2e0-50c6148f8f06", name: "Ghent", art: "ghent", at: "50%",
      city: "UklGRjgBAABXRUJQVlA4ICwBAACwBgCdASoeABQAPtFUokuoJKMhsAgBABoJbACdMoJYBhVR4AdwLhoZRuWK6NBw2TmM8cfGEv5MweRMolq8AAD+eKv1E3ievt5dvMoeiV10J1KS1y/Wme53f5vFPjN1eOCMi54bFRw2g1kfTNi9P13QEFe2N7zn2GSvwBTn/MHJBe3DP5MINoDJ3Nx6zLIe1104gIOUp6q6HzR2174u1g9uhuGp3ZHcnpnvVs8a6I4VCD3IZgSz8JNg2/Apf2bFnfJ/iqmxYZrHxyDvkS9NU1vpVhkucKIRBj7D0bu2+zOTsQIDcIo5sc2CXwgs3WrCPvgSCp5Ei2kJyM5/CvAqM8cEKHMYZEgCk7/j7jY/4NS+nP+l20+gQTW0gdPPcBaNUmHuZG8pyAIZx5rr3AA=" },
    { id: "e8de8a69-6f50-4121-ba20-45bb62d8ec23", name: "Kraków", art: "krakow", at: "35%",
      sunset: "UklGRrQAAABXRUJQVlA4IKgAAABwBQCdASoUABQAPp1EmUolo6IhqA1QsBOJZgCdMoR092AB2SFGXGg/fEhEGO7fQS75vzgAAP7006+Tr42Lbg3Ds04xkgN8f6VrrxS9/3y/THCoZjl79bx7gnt4lY0cV/omowj2Tce60fOlSJfXYkkuk6nDYUqFNzf5xSp8miDWKe/R3S1jkcQ7Rnuwz1wroxKEUQg2BxyW5Qsx90V6bDfRDxQc5eQAAAA=",
      night: "UklGRq4AAABXRUJQVlA4IKIAAACQBQCdASoUABQAPp1CmkklpCKhMBgIALATiWQAnTKEeY9/gdWxY8idnawfHXPwNlWq277igAD+9obRgD+TJw/oa0PfOyBrXKFuMysorZ0qh31e7uW5T43jaN+hzwE7KlUyYwOIVJtRhbdxZtMjLA8eZqnGBPWa6ozciO3jmIsIH7s9PLRS0hCyi2H0rexKdxQZsvjfHapOZxIJDAwAJR3AAAA=" },
    { id: "c9d02937-25fd-4c1b-9b15-51d2233ffe78", name: "Kandy", art: "kandy", at: "50%",
      city: "UklGRhIBAABXRUJQVlA4IAYBAAAwBgCdASoeABQAPtFao00oJSMiMBgIAQAaCWwAnTKEfQEAOf/APt22nlhPiOkKZVzKvAVJsqzOwd8AAP55AaGquSlHdE3ZLJmvmq18i+AtOF8yekmC13OqiJmy80bUeHLGnzsNaGU8z2elOee5Y6s5htCWtv+HgWS/yn0DSqztNwz3/pUjLDubtGm7iw0+a1MWe/q/FdST7JcDYO+ozh8GXGyxonoYlDWb+PTpSgosaqnaGaR0ncI7lBzSqmIjojfWTW9CgLCp9m8nxFvzDznxVGyJAPkBpyxnI3Zfk5aVugU0PLDPFdGr9ki3DUs89GpsqFaI92OwPuFggUP0BuAfq9h8QAAA" },
    { id: "fac9dbe4-c326-455e-ac14-94e992bb5d06", name: "Auckland", art: "auckland", at: "50%",
      city: "UklGRioBAABXRUJQVlA4IB4BAADQBgCdASoeABQAPtFapE0oJSOiMBgIAQAaCWwAnTMkrKCc89vZPFYdnpEASDpoXdmOPQ0mduIVGN37Ovv3XAAA/qvkqnL9UGMszjCj6u15KYt9vo0Im3kreXML6eLvlENcbe3TvwTFlfOlXVttoHmk8tI0RW3WNYKSpDZVE55uJfr2EIFJwV/7vWdhQ0TmevIfMXk4HvF9Moa380PDtTEHOQbpzVHGhGrXTlPLqArDjpqgSRXfKtsjuOsWAR4KDVj07FPJ1kSKSl0sFGrltNXLORSh5aPmoTqoF/z470HZWnyneyltgbjC+F5GTNG7xoiD6gg6mchJ76Odk41EwLckPGawN0SMpvsuUkgP+FdTBZ8ENZBaIHrVEhPEkAAA" },
    { id: "81dc5d24-d772-40e1-97b2-2df2f04970ab", name: "Riga", art: "riga", at: "50%",
      city: "UklGRgIBAABXRUJQVlA4IPYAAACQBgCdASoeABQAPtFepE6oJSMiKAqpABoJbACdMoRwJ9Iqfz/54AYzud1UiUNyAwyZoktpGEV6jTHDlktMAP7U/PFKSmTj1q/GOOVaDpkFC7Vx9XLzKhsT1zkCr0fiH8BPY2Cgyfz1lp8ds+jT8+IPrI7GbSNPQ0OHpNLT8980ElIppD8q8DBXtaw/hnqwKRFJebwiTDgjXc8Dc7bmzu9H8oKc4zBz/tczstvqA0cE57eyUcpu+WhC52rp/Ow6x6nqCv1goDs9piYs/XZykUevWDFQUBc/9oc8QYJZ70Vp5wH20UxEVMriXVrsPFDj7JuGMx3YAAA=" },
  ];
  // On the site a page has an address of its own, such as /lisbon. A file on disk only has the part after #.
  const served = location.protocol.startsWith("http");
  const addressOf = (name) => served ? (name === "home" ? "./" : name) : "#" + name;
  let C = CASES.at(-1);
  const people = JSON.parse(document.getElementById("people").textContent); // all 22, from cast.py
  let lost = false; // the case in the address may exist, but the server did not answer
  let online = served; // nod can only be asked when the server answers. It nearly always does, so nothing waits for it
  let mine = []; // what the server says about the cases this browser ordered, newest first
  let timer; // a screen has at most one, and show() stops it
  let redraw; // what "All mysteries" does with fresh news about them. show() clears it too
  let redrawMusic; // the same for "The soundtrack", when the music starts, stops or changes
  if (!C) {
    app.append(el("p", { class: "paper missing" }, "The case file (case.js) could not be loaded."));
    return;
  }
  let state;
  // The best rank for each solved case. It stays in this browser, or only on this page when storage is blocked.
  const saved = () => { try { return { ...JSON.parse(localStorage.getItem("ranks")) }; } catch { return {}; } };
  let best = saved();
  const rankOf = (one) => RANKS[best[keyOf(one)]];
  const isMastered = (one) => best[keyOf(one)] === RANKS.length - 1; // solved as chief inspector, which opens Vesper mode for this case
  function keepRank(one, got) {
    best = { ...best, ...saved() }; // another tab may have added one
    if (rankOf(one) && best[keyOf(one)] >= got) return;
    best[keyOf(one)] = got;
    try { localStorage.setItem("ranks", JSON.stringify(best)); } catch { /* not remembered */ }
  }

  // How many places each case has shown its player, for the postcards. Kept like the ranks, and still
  // under their first name, or players would lose the ones they have.
  const savedPlaces = () => { try { return { ...JSON.parse(localStorage.getItem("posters")) }; } catch { return {}; } };
  const places = savedPlaces();
  const reachedIn = (one) => placesReached(one, places[keyOf(one)], !!rankOf(one));
  /** Another tab may have added some, and this one may not have been able to save. So the higher number wins. */
  function readPlaces() {
    for (const [key, got] of Object.entries(savedPlaces())) if (!(places[key] > got)) places[key] = got;
  }
  function keepPlaces(one, got) {
    readPlaces();
    if (placesReached(one, places[keyOf(one)]) >= got) return;
    places[keyOf(one)] = got;
    try { localStorage.setItem("posters", JSON.stringify(places)); } catch { /* not remembered */ }
  }

  // The result of the last daily mystery: { day, marks, rank, streak }
  let lastDaily = null;
  function keptDaily() {
    try {
      const kept = JSON.parse(localStorage.getItem("daily"));
      if (Number.isInteger(kept?.day) && Array.isArray(kept.marks)) lastDaily = kept;
    } catch { /* storage blocked: only this page remembers */ }
    return lastDaily;
  }
  function keepDaily(result) {
    lastDaily = result;
    try { localStorage.setItem("daily", JSON.stringify(result)); } catch { /* not remembered */ }
  }
  const today = () => dayOf(new Date());
  /** Only with the server: without it most cases are missing, and the day would get another one than everywhere else. */
  const todaysCase = () => served && online ? dailyCase(publicCases(), today()) : undefined;

  // The last unfinished chase, because a phone loads the page again after a while in the background.
  const keptChase = () => { try { return JSON.parse(localStorage.getItem("chase")); } catch { return null; } };
  function keepChase() {
    try { localStorage.setItem("chase", JSON.stringify(keep(C, state))); } catch { /* a reload starts it afresh */ }
  }
  function forgetChase() {
    if (keptChase()?.case !== keyOf(C)) return; // another tab may be in the middle of another case
    try { localStorage.removeItem("chase"); } catch { /* storage blocked */ }
  }

  // Flynn's five notes in a first chase. Each is shown once in this browser, and to nobody who has finished a chase before.
  const NOTES = {
    ask: { art: "flynn-wave", text: () => "These people saw something. Start with one who knows the way. Every question costs time.", button: () => "Got it" },
    go: { art: "flynn-read", text: () => "That was a clue about the route. " + (hasFacts() ? "Compare it with the facts of each " + placeWord() + ", then tap the one that fits." : "Find the " + placeWord() + " that fits, and tap it."), button: () => "Show me the " + placesWord() },
    files: { art: "flynn-think", text: () => "That one saw the thief. Compare the clue with the suspects. You need a name by the last stop.", button: () => "Show me the suspects" },
    warrant: { art: "flynn-type", text: () => "Your warrant names the suspect you will arrest at the last stop. Pick one now or later, and change it as often as you like. Then press Done to go on with the chase.", button: () => "Got it" },
    clock: { art: "flynn-phone", text: () => "Take all the time you need to think. The clock at the top is the time in the story. It moves only when you question a witness, travel or phone the bureau.", button: () => "Got it" },
  };
  /** The recording of a note. The oldest cases have no facts to compare, and their note about the route stays silent. */
  const sayNote = (kind) => (kind !== "go" || hasFacts()) && globalThis.Score?.say("flynn-note-" + kind + (kind === "go" ? "-" + placeWord() : ""));
  // What "Help" says instead, where the note above speaks of a moment that may be long ago.
  const AGAIN = {
    go: () => "A clue about the route leads to the next " + placeWord() + ". " + (hasFacts() ? "Compare it with the facts of each " + placeWord() + ", then tap the one that fits." : "Find the " + placeWord() + " that fits, and tap it."),
    files: () => "Those who saw the thief describe one of five suspects. Compare their clues with the suspect files. You need a name by the last stop.",
    warrant: () => "Your warrant names the suspect you will arrest at the last stop. Pick one here, now or later, and change it as often as you like.",
  };
  let noted = [];
  function notesShown() {
    try { noted = [...new Set([...noted, ...JSON.parse(localStorage.getItem("tour") || "[]")])]; } catch { /* storage blocked: only this page remembers */ }
    return Object.keys(best).length || Object.keys(places).length ? Object.keys(NOTES) : noted;
  }
  function keepNotes(...names) {
    noted = [...new Set([...notesShown(), ...names])];
    try { localStorage.setItem("tour", JSON.stringify(noted)); } catch { /* not remembered */ }
  }
  // A chase inside one city has no cities to choose from.
  const placeWord = () => unit(C) === 60 ? "city" : "place";
  const placesWord = () => unit(C) === 60 ? "cities" : "places";

  function el(tag, props, ...kids) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(props || {})) {
      if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else if (value === true) node.setAttribute(key, "");
      else if (value !== false && value != null) node.setAttribute(key, value);
    }
    node.append(...kids.flat(Infinity).filter((kid) => kid != null && kid !== false));
    return node;
  }

  function picture(file, alt, className) {
    // "loading" comes first: Safari starts the download as soon as "src" is set.
    const img = el("img", { loading: "lazy", src: "assets/" + file + ".webp", alt });
    const frame = el("div", { class: "picture " + (className || "") }, img);
    img.addEventListener("error", () => {
      img.remove();
      if (alt) {
        frame.setAttribute("role", "img");
        frame.setAttribute("aria-label", alt);
      }
    });
    return frame;
  }

  const hoursText = (n) => spanText(C, n);
  const suspect = (id) => C.suspects.find((p) => p.id === id);

  function show(name, ...nodes) {
    clearInterval(timer);
    redraw = redrawMusic = null;
    document.body.dataset.screen = name;
    live.textContent = "";
    app.replaceChildren(...nodes.filter(Boolean)); // a part that is left out would be written as "false"
    document.documentElement.style.scrollPaddingBottom = ""; // nod's note may have set it
    window.scrollTo(0, 0);
    const heading = app.querySelector("h1");
    heading.tabIndex = -1;
    heading.focus({ preventScroll: true });
    tell();
    if (["title", "city", "travel", "wrong", "liar", "end"].includes(name)) globalThis.Score?.suit(C.space || C.order?.mood === "space" ? "space" : "trio"); // other pages keep what plays
    globalThis.Score?.scene(name, state?.status, state && isUrgent(C, state));
  }

  const askNod = (props, text = "Have nod write a new one") => online && el("a", { href: "story", ...props }, text);

  function homeScreen() {
    document.title = "On the Fly";
    // Until the server answers, only the built-in cases are here. The first city shows anyway, or the picture would change a moment later.
    const caseOf = (city) => CASES.find((one) => keyOf(one) === city.id);
    const cities = HERO.filter((city) => !started || caseOf(city));
    const play = el("a", { class: "cta" });
    const tag = el("span", { class: "tag" });
    const views = cities.map((city) => ["sunset", "night", "city"].filter((kind) => city[kind]).map((kind) => {
      const view = picture(kind + "-" + city.art, "", kind === "city" ? "" : kind);
      view.style.setProperty("--at", city.at);
      view.style.setProperty("--small", 'url("data:image/webp;base64,' + city[kind] + '")');
      return view;
    }));
    let at = -1;
    const next = () => {
      at = (at + 1) % cities.length;
      const city = cities[at];
      play.textContent = "Play the " + city.name + " case";
      play.href = addressOf(city.id);
      tag.textContent = caseOf(city)?.title || "";
      // A hidden picture is not downloaded, so only this one and the next are fetched.
      views.forEach((pair, i) => pair.forEach((view) => {
        view.hidden &&= i !== at && i !== (at + 1) % cities.length;
        view.classList.toggle("on", i === at);
      }));
    };
    const calm = matchMedia("(prefers-reduced-motion: reduce)");
    views.flat().forEach((view) => { view.hidden = true; });
    next();
    show("home",
      el("main", { class: "hero" },
        el("div", { class: "pitch" },
          el("h1", {}, "An AI agent writes the mystery.", el("br"), "You catch the thief."),
          el("div", { class: "ways" }, play, askNod({ class: "cta quiet" }, "Have nod write yours")),
          served && el("p", { class: "today" }, el("a", { href: addressOf("tour") }, "Watch the tour"), ": two minutes with Flynn"),
          served && el("p", { class: "today" }, el("a", { href: addressOf("daily") }, "Today's mystery"), ": the same one for everyone")),
        // Pressing it also stops the changing, so a player can stay with a city.
        el("button", { class: "city", type: "button", onclick: () => { clearInterval(timer); next(); } },
          views, tag, el("span", { class: "sr" }, " Show the next place"))));
    timer = setInterval(() => document.hidden || calm.matches || play.matches(":hover, :focus") || next(), 4000);
  }

  function howScreen() {
    document.title = "How it works | On the Fly";
    show("how", el("main", {},
      el("section", { class: "band" },
        el("div", { class: "page" },
          el("h1", {}, "How it works"),
          served && el("p", { class: "meet" }, el("a", { href: addressOf("tour") }, "Watch the tour"), ", a short video with Flynn"),
          el("ol", { class: "tiles" },
            step("how-write", "An android in a black hat and trench coat types at a desk at night. Red pins on a world map mark the chase", "nod writes the case",
              "The cases are written with ", el("a", { href: "https://github.com/n8n-io/nod" }, "nod"), ", an AI agent by n8n. It reads about real places on the web and writes a story around five of them. ", el("a", { href: addressOf("why-nod") }, "Why nod?"), " The detective in the picture is ours, and is called ", el("a", { href: addressOf("flynn") }, "Flynn"), "."),
            step("how-test", "Another robot follows footprints with a lantern", "Another AI tests it",
              "It must solve the case without seeing the answer. If a clue is unfair, it is written again. If it still fails, the case is thrown away."),
            step("how-solve", "Five dark figures behind glass, and a red bag on the floor", "You solve it",
              "Question witnesses, choose where to go next, and name one of five suspects. Be quick: the thief is about to meet a buyer.")))),
      // A real case from the log of 27 December 2026. The clues are word for word: do not edit them.
      el("section", { class: "page rejected" },
        el("div", {},
          el("h2", {}, "A case that was thrown away"),
          el("p", {}, "This really happened, on 27 December 2026. nod was writing a case in Mumbai, and the right next stop was Marine Drive.")),
        el("ol", {},
          el("li", {}, el("h3", {}, "nod writes a clue"),
            el("blockquote", {}, "“They bought chai, paid in coins, and wanted to know if the next stop was still busy on a Tuesday.”")),
          el("li", {}, el("h3", {}, "The other AI objects"),
            el("p", {}, "It does not know the answer. It says this clue does not fit Marine Drive.")),
          el("li", {}, el("h3", {}, "nod repairs it"),
            el("blockquote", {}, "“They bought chai, paid in coins, and said the next road was built on land taken back from the sea.”"),
            el("p", {}, "Marine Drive is exactly that. The new clue passes.")),
          el("li", {}, el("h3", {}, "The case still fails"),
            el("p", {}, "Another clue in the case was still unfair, so nobody can play it.")))),
      el("section", { class: "page credit" },
        el("h2", {}, "What inspired us"),
        el("p", {}, "Our game owes its idea to the mysteries of Dan Brown and Agatha Christie, to the city by city ", el("cite", {}, "Noir"), " books of Akashic Books, to ", el("cite", {}, "Where in the World Is Carmen Sandiego?"), " and to the board game ", el("cite", {}, "Scotland Yard"),
          ". It is an independent project, not connected to any of them. The characters, cases and pictures were made for this game."))));
  }

  // Every sentence must be true: check it when the game keeps, counts or sends something new.
  function privacyScreen() {
    document.title = "Privacy | On the Fly";
    const part = (heading, ...words) => [el("h2", {}, heading), el("p", {}, ...words)];
    show("privacy", el("main", { class: "page" },
      el("h1", {}, "Privacy, in plain words"),
      el("p", {}, "On the Fly is a free hobby project. No account, no cookies, no ads, no trackers, and nothing is sold. Last updated 2 January 2027."),
      ...part("What stays in your browser",
        "Your best rank for each case, how many of its places you reached, for your postcards, your last unfinished chase, so that you can continue it, your result of the last daily mystery and how many days in a row you solved it, light or dark mode, whether easier reading is on, whether the sound is on, whether you hear the music, the voices or both, which soundtrack you chose, which of Flynn's notes for new players you have seen, the newest release you were told about, the links to the cases you ordered, and a secret code, if the person who runs the site gave you a link that adds your browser, and whether our server still knows that code. To show how your cases are doing, the game asks our server about them, and to show your postcards it asks for the private cases you played. We do not write down who asks. If you clear this site's data, all of this is gone, also your links to your cases."),
      ...part("What we count",
        "How often each case is started, how far chases get, how they end and with which rank, whether the player spots the liar, and how often Vesper mode is played and Vesper is caught. We keep these as totals for each case and day. We also save the time, to the minute, when a case is opened and when it is started. Nothing we save says who it was. But a private case may have had just one player, and then these times can show when that person played. We leave out the plays of browsers that the person who runs the site has added, from the moment the order page shows them the badge described below."),
      ...part("When you order a case",
        "We keep what you chose from the lists, also who is playing and where it starts, the case, and nod's work on it: its drafts and notes, when, for how long, what went wrong and what it cost. This also goes for a case that fails. You type nothing, and we do not store who ordered it. We only note when it was the person who runs the site, so that our own orders do not count as yours."),
      ...part("Private means unlisted, not locked",
        "Anyone with the link can play your case, and can read nod's thoughts while it is being written. The person who runs the site could open it too."),
      ...part("Who helps us",
        el("a", { href: "https://www.cloudflare.com/privacypolicy/" }, "Cloudflare"), " passes on your visit to onthefly.cc and sends most of the pictures, the music, the voices, the fonts and the video of the tour, and ",
        el("a", { href: "https://fly.io/legal/privacy-policy/" }, "Fly.io"), " runs the server. Like any web host, they see your internet address and some details of your browser. If a connection fails, your browser may report that to Cloudflare. Our own server does not write down your address."),
      ...part("So that one visitor cannot use up everything",
        "Our server counts how often each connection asks: five orders a day, and far more pages in a minute than a player needs. It counts in its memory only, under a code made from your internet address with a key that changes every day. The address and the code are never saved to a disk or a log, and every day starts from zero. The count of orders stays when we install a new version of the game. People who share a connection share its limits. The person who runs the site can add single browsers by name, such as their own phone. We call this the Chief's badge. Such a browser sends its secret code with each order, and each time it opens the order page, to ask whether the code still counts. Those orders do not count towards the five. We keep the name, the day it was added and a code made from the secret, but not which orders it made."),
      ...part("So that only people order cases",
        "When you send an order, the order page can load a check by ", el("a", { href: "https://www.cloudflare.com/turnstile-privacy-policy/" }, "Cloudflare Turnstile"),
        ". Cloudflare then looks at your browser and your internet address to tell you from a script, and tells our server only yes or no. We keep neither the answer nor anything about you. No other page loads it, and it does not run before you send an order."),
      ...part("What the AI gets",
        "Your choices and the case itself. They go through ", el("a", { href: "https://openrouter.ai/privacy" }, "OpenRouter"),
        " to the companies behind the AI models. nod also looks up places with a web search, and its makers may count how it is used. The name of the stolen object goes into later orders, so that nothing is stolen twice. About you it says only what you picked under \"Who is playing?\"."),
      ...part("Where we watch the AI",
        "To see what a case costs and where its writing gets stuck, OpenRouter can send ", el("a", { href: "https://langfuse.com/privacy" }, "Langfuse"),
        " the numbers of each AI call: the model, the time, how long it took, its size and cost, whether it failed, and which version of the game and of our instructions to nod it used. Never the text, your choices or the link to your case. A code stands for the case, and nobody can turn it back into the link."),
      ...part("When something breaks",
        "Our server can tell ", el("a", { href: "https://sentry.io/privacy/" }, "Sentry"),
        " about an error, so that we hear of it: what kind it was, where in our code, when, in which version of the game, and at which stage of which case. For the case it gets only the first 8 characters of its code, which are not enough to open it. Never the text of the case, your choices, your internet address or anything else about you."),
      ...part("How long it stays",
        "Cases, totals and times have no end date. You can ask us to delete a case you ordered. Then its file and the pictures only it uses are removed. So that an accident does not lose the cases, we can copy them once a day, with their pictures and our records, to a private store at Cloudflare. Nobody can open it with a link. Each copy stays there for up to 30 days, so a deleted case is gone from there after that time, or sooner if you ask for it. Our records keep what was chosen, when, what went wrong, what it cost, how often it was played, and when it was opened and started. The server's log and nod's own database can still quote parts of it. The numbers of AI calls at Langfuse have no end date either, and they stay when a case is deleted. Errors at Sentry are gone after 90 days at most."),
      ...part("Ask us",
        "For questions, or to have a case deleted, write to ", el("a", { href: "https://github.com/darth-dodo" }, "@darth-dodo"), " on GitHub: ",
        el("a", { href: "https://github.com/darth-dodo/on-the-fly/issues" }, "open an issue"), ". That needs an account there. Issues are public, so leave out the link to your case and anything personal. We will agree there on how you can tell us which case it is.")));
  }

  // For players, not a copy of CHANGELOG.md. Written as JSON, because tests/test_whats_new.py reads it.
  // A release that is about Flynn or Vesper can have "flynn" or "vesper": a pose, and what it says when tapped: one line, or a list with one for each tap. Then no suspect stands there.
  // "suspect", an id from cast.py, picks who stands there. Without either it is whoever is next.
  const FACES = ["smiling", "surprised", "annoyed"]; // from left to right in each faces- picture
  const EXCUSES = [
    "I was nowhere near VERSION.",
    "It was like that when I got here.",
    "I only came in to ask the time.",
    "That is not my suitcase.",
    "I have never even met a VERSION.",
    "Ask anybody. I was at the opera.",
    "I would like a word with whoever drew this.",
    "I have a receipt for all of it.",
    "I was asleep for most of VERSION.",
    "Please stop tapping. I bruise easily."
  ];
  const ANSWERS = EXCUSES.filter((one) => !one.includes("VERSION")); // those that fit without a release
  const WHATS_NEW = [
    {
      "version": "0.26.0", "name": "The Thief Who Came In from the Cold",
      "vesper": { "pose": "watch", "says": ["I came in from the cold, darling. You are late.", "You were followed. By me."] },
      "lines": [
        "Dawn, and cold enough to see an alibi. Five new mysteries for the Berliner in you, and five for the Mumbaikar.",
        "Ask for a real theft, and it is confirmed before nod writes a word. We trust nobody, and that includes history.",
        "Start in one of twelve famous cities now, from Buenos Aires to New York. No papers needed.",
        "New to the service? Watch the tour. Flynn shows you around and does not ask who sent you."
      ]
    },
    {
      "version": "0.25.0", "name": "True Noir",
      "flynn": { "pose": "think", "says": ["It was a dark and stormy night. I checked the records.", "The truth is a good disguise. Nobody expects it."] },
      "lines": [
        "Rain on the window. Five new files on the desk. Each one began with a theft that really happened.",
        "We made the arrest, but the file stayed open. Win a case now, and it tells you the true story behind the clues.",
        "The radio played a new tune, On the Fly. It ends with an arrest. Some covers went dark: one thing, one light.",
        "Turn off the music and keep our voices, or the other way round. And if you ever wondered why nod: that file is open."
      ]
    },
    {
      "version": "0.24.0", "name": "Dial V for Vesper",
      "vesper": { "pose": "cord", "says": ["You rang, darling?", "Do not hang up. I already did."] },
      "lines": [
        "The phone rings. Flynn picks up, and for the first time you can hear it. Turn the sound on.",
        "Somebody else is on the line. Vesper has a voice too, and uses it to be a step ahead. A computer made both.",
        "We traced the call to one of 14 cities. They take turns on the home page now.",
        "Vesper suggests we meet. You pick the city: one simple question now decides where your story starts."
      ]
    },
    {
      "version": "0.23.0", "name": "Grand Theft Atlas",
      "flynn": { "pose": "read", "says": ["Anyone can steal a car. This took geography.", "They took the atlas. I know the way by heart."] },
      "lines": [
        "It starts in your city, if it is one of our 314. Somebody has just left with the atlas.",
        "The crime looks familiar. Ask for one inspired by a real theft, over 100 years old, and win to read what happened.",
        "The thief finally comments. Win a new case and read the diary: the same chase from the other side, with better excuses."
      ]
    },
    {
      "version": "0.22.0", "name": "Thirty to Catch a Thief",
      "lines": [
        "All mysteries starts with our 30 best, eight of them brand new. Eight more wait further down and claim not to mind.",
        "New mysteries play fairer. No clue asks for birthstones or latitudes, and witnesses recall the odd things thieves do.",
        "The postcards page folds, and you can search it or see where some are missing. The thief is not in there. We looked.",
        "The soundtrack comes as one album. Played from first to last, it tells the story of a case. Flynn hums along."
      ]
    },
    {
      "version": "0.21.0", "name": "See You, Space Detective", "suspect": "wilma",
      "lines": [
        "Two mysteries on a new shelf, Nowhere on Earth. Pack light. There is no lost property office up there.",
        "You can order a chase in space too, if you find out how. Keep asking for Noir. It gets darker, and then there are stars.",
        "Or stay closer and order one around the Mediterranean. The thief packed sunglasses, which rules out nobody.",
        "Every new mystery has its own cover and begins somewhere new. The thief was getting comfortable."
      ]
    },
    {
      "version": "0.20.0", "name": "From Vesper, with Love",
      "vesper": { "pose": "envelope", "says": "For you, darling. Do take your time opening it." },
      "lines": [
        "Solve a case as chief inspector, then play it against Vesper, the buyer. Charming, and a step ahead. Still in beta.",
        "Vesper warns a witness, hurries the meeting or cuts your line to Flynn. It depends on how you play. Nothing personal.",
        "A daily mystery: one case a day, the same for everyone. Share how it went without giving the thief away.",
        "Vesper brought two tracks of music, and the soundtrack now has covers and is sorted by mood. Vesper insisted."
      ]
    },
    {
      "version": "0.19.0", "name": "Wish You Were Here", "suspect": "haroon",
      "lines": [
        "Every track you take home now has a cover, for the shelf of your music player. Dust jacket not included.",
        "Downloads are MP3s with proper names, such as \"On the Fly - Bombay 1974.mp3\". Flynn is proud of the filing.",
        "The postcards page shows yours first. Mysteries you have not played wait together on one shelf, trying not to stare."
      ]
    },
    {
      "version": "0.18.0", "name": "Ten Seconds to Midnight",
      "lines": [
        "Pictures are about half the size, so the game opens faster, most of all on a phone. The thief asked us not to.",
        "The home page usually opens at once, even when our server is asleep. The thief sleeps less.",
        "A link to a case shows its first picture sooner. If our server is still waking up, the page waits for it.",
        "The footer no longer jumps while a page loads. It was nervous. We had a word."
      ]
    },
    {
      "version": "0.17.0", "name": "The Unfinished Chase",
      "lines": [
        "If your phone reloads the page during a chase, you can continue where you were. The thief hoped otherwise.",
        "Win a case, and the next one may bring back the suspect you just arrested. Awkward for everyone.",
        "Each collection of mysteries has a page you can share, and a shared result dares your friends to beat you.",
        "A second visit on the same day loads faster, and Flynn now watches from the browser tab. Very small. Very alert."
      ]
    },
    {
      "version": "0.16.0", "name": "उस टैक्सी का पीछा करो! (Follow That Taxi!)",
      "suspect": "bhavesh",
      "lines": [
        "Three fast soundtracks for a chase: a ticking orchestra, a small band in a hurry, and an old Hindi film.",
        "Each one gets more nervous when your time runs short. It is not judging you. It is only counting.",
        "Music to take home now loops. Put it on repeat, and the end meets the start again, like most suspects.",
        "After hours has left the band. It was Midnight trumpet in a different coat, and we have witnesses."
      ]
    },
    {
      "version": "0.15.0", "name": "The Queen's Necklace",
      "suspect": "revathi",
      "lines": [
        "Six new mysteries from a very busy city by the Arabian Sea and its neighbour with the lakes. Mind the crowd.",
        "A new soundtrack for the small hours: low saxophone, congas, and nobody with a good reason to be out.",
        "The chase shows all five stops, and a Help button brings Flynn back. Flynn has the answer ready.",
        "All mysteries has shelves, best stories first. The result page is about half as long. The excuses are not."
      ]
    },
    {
      "version": "0.14.0", "name": "The Chief's Badge",
      "flynn": { "pose": "read", "says": "I have a page of my own now. I read it twice. No further questions." },
      "lines": [
        "Flynn has a page now, and you can question the detective. So far, nobody has got a confession.",
        "Missed a release? The game tells you once, then lets it go. Unlike the detective.",
        "The news that your ordered case is ready stays in view while you scroll. You can run, but it follows.",
        "The Chief gives out badges now. We asked for one too. The Chief is still thinking about it."
      ]
    },
    {
      "version": "0.13.0", "name": "Play It Again, Flynn",
      "flynn": { "pose": "phone", "says": "Of all the phones in all the bureaus, it had to ring on mine." },
      "lines": [
        "Take the music home: all five soundtracks, ready to download. The trumpet player was not consulted.",
        "Three older mysteries have fairer routes now. The wrong ones are properly wrong.",
        "If only the clues of your order are unfair, they get up to three more rewrites. The clues have apologised."
      ]
    },
    {
      "version": "0.12.0", "name": "The Android in Black",
      "flynn": { "pose": "wave", "says": "An android in black? Never met one. Nice coat, though." },
      "lines": [
        "Meet Flynn, the detective at the desk. Black coat, black hat, and an android. The seam at the neck gives it away.",
        "Flynn explains your first chase in three short notes. Stuck? Phone the bureau, once per chase. It costs you time.",
        "Lost the thief? See which clue did not fit and where your time went. The thief has declined to comment.",
        "nod writes in three moods. Officially. Those who like it Noir, and insist, may find otherwise."
      ]
    },
    {
      "version": "0.11.0", "name": "The Raised Eyebrow",
      "lines": [
        "An \"Aa\" button makes every page easier to read, with a plain font, more space and no shouting in capitals.",
        "The briefing and the chase follow dark mode now, and their small text is larger. The thief preferred it tiny.",
        "Tap a suspect's portrait to question them. The first tap surprises them. The second annoys them.",
        "A new mystery through Africa, and a calmer result page. nod has its own place there, and is very proud of it."
      ]
    },
    {
      "version": "0.10.0", "name": "The Rogues' Gallery",
      "lines": [
        "Meet all 20 suspects: smiling, surprised and annoyed. Each of them has an excellent alibi.",
        "Five new mysteries: one each through Europe, Asia, Oceania, North America and South America.",
        "A gallery keeps the postcards from the places you reach. The first one of each mystery already hangs there.",
        "One more postcard at the end of a chase, with a line from nod. Best read aloud."
      ]
    },
    {
      "version": "0.9.0", "name": "The Usual Questions",
      "lines": [
        "Ordering a case now takes one question: who is playing? nod works out the rest.",
        "Three new mysteries: South America, Oceania and North America. The thieves have been collecting air miles.",
        "All mysteries starts with a bit of everywhere, and you can sort it by newest, most played or easiest.",
        "The music plays on while you brief nod, and there is a button to stop it."
      ]
    },
    {
      "version": "0.8.0", "name": "The One That Got Away",
      "lines": [
        "You can give up a chase and keep the postcards. The thief sends regards.",
        "Only the clues tell you the right route now. The guidebook and the clock no longer let it slip.",
        "All mysteries has a search and filters, so you can find one you have not solved.",
        "A privacy page says in plain words what is stored, and what is not."
      ]
    },
    {
      "version": "0.7.0", "name": "The Paper Trail",
      "lines": [
        "In a new case, every route has a guidebook. It is enough to solve every clue, even if you have never been there.",
        "A new case can stay on one continent. There are six to choose from. The penguins were not asked.",
        "Far fewer new cases should be thrown away before you can play them.",
        "Skipping the gossip at the last stop is no longer enough to beat the buyer. Nice try."
      ]
    },
    {
      "version": "0.6.0", "name": "The Calling Card",
      "lines": [
        "The game has its own address, onthefly.cc. The old one still works.",
        "Take the postcards home. After an ending, there is one for each place you reached.",
        "Send someone a link to a case, and it shows the title, the briefing and a picture of the first stop.",
        "A wrong address leads to a lost suitcase and a way back, not to a line of code."
      ]
    },
    {
      "version": "0.5.0", "name": "The Getaway",
      "lines": [
        "The thief now meets a buyer at a fixed time. Get there first and you catch both.",
        "Come late and you can still catch the thief. The buyer does not wait.",
        "A choice that would make you too late says “Misses the buyer” before you make it.",
        "In the last hours before the meeting, the clock turns red and the music hurries up."
      ]
    },
    {
      "version": "0.4.0", "name": "The Red-Eye",
      "lines": [
        "If a case has a liar, you can say who it was when you make the arrest. The ending crosses out the lie.",
        "Every solved case earns a rank, up to chief inspector. Your browser remembers your best one.",
        "Trips now fill the page, above the clouds or in a taxi, by day or by night. Legroom is not included."
      ]
    },
    {
      "version": "0.3.0", "name": "The Usual Suspects",
      "lines": [
        "Every new case has a twist: a witness who lies, an answer that comes late, or no trick at all. We say which.",
        "15 new suspects make it 20. Each new case has five of them, and all five look guilty.",
        "Cannot decide what to order? “Surprise me” does it for you, in one click."
      ]
    },
    {
      "version": "0.2.0", "name": "The Private Eye",
      "lines": [
        "Every case you order is now private. Only people with its link can play it.",
        "A bar tells you when your case is ready, or could not be written. It never interrupts a chase.",
        "You can read the thoughts of nod, our AI writer, while it works on your case. It has many.",
        "There is a new home page, a page with all mysteries, and a dark mode for night shifts."
      ]
    },
    {
      "version": "0.1.0", "name": "The First Case",
      "lines": [
        "The chase begins: question witnesses, choose where to go next, and name one of five suspects in time.",
        "Order a case of your own. You choose the place and what the clues are about, and nod writes it.",
        "Turn on the music, and it changes with the chase."
      ]
    }
  ];

  /** Hindi in a text gets its language, so that a screen reader says it right. */
  function marked(text) {
    return text.split(/([\u0900-\u097f][\u0900-\u097f !]*)/).map((part) => /^[\u0900-\u097f]/.test(part) ? el("span", { lang: "hi" }, part) : part);
  }

  function whatsNewScreen() {
    document.title = "What's new | On the Fly";
    if (served) knowsRelease();
    show("whats-new", el("main", { class: "page" },
      el("h1", {}, "What's new"),
      WHATS_NEW.map(({ version, name, lines, flynn, vesper, suspect: chosen }, at) => {
        const excuse = el("p", { class: "excuse", role: "status" });
        const list = el("ul", { id: "release-" + version, hidden: at > 0 }, lines.map((line) => el("li", {}, line))); // only the newest is open at first
        const toggle = el("button", { type: "button", "aria-expanded": String(!at), "aria-controls": list.id,
          onclick: () => { list.hidden = !list.hidden; toggle.setAttribute("aria-expanded", String(!list.hidden)); } }, marked(name));
        return el("section", {},
          el("h2", {}, toggle),
          el("p", {}, "Case " + version + ", closed"),
          served && (flynn ? androidBeside("flynn", flynn, excuse) : vesper ? androidBeside("vesper", vesper, excuse) : bystander(WHATS_NEW.length - 1 - at, version, excuse, chosen)), // counted from the first release, so everyone keeps their place
          excuse,
          list);
      })));
  }

  /** A suspect who happens to stand next to a release. Nothing on the page says that they can be tapped. */
  function bystander(number, version, excuse, chosen) {
    const one = people.find(({ id }) => id === chosen) || people[number % people.length];
    const button = el("button", { type: "button", class: "bystander", onclick: () => look((face + 1) % FACES.length) }, picture("faces-" + one.id, ""));
    let face;
    function look(next) {
      face = next;
      button.style.setProperty("--face", face);
      button.setAttribute("aria-label", one.name + ", " + FACES[face]);
      const says = ["", "Me?", EXCUSES[number % EXCUSES.length].replace("VERSION", "version " + version)][face];
      excuse.textContent = says && "\u201c" + says + "\u201d";
    }
    look(0);
    return button;
  }

  const POSES = { wave: "waving", think: "thinking", read: "reading", phone: "on the phone", tired: "tired" }; // the flynn- pictures

  /** Flynn or Vesper next to a release. Like the suspects, but without an excuse to make: one tap and it talks, the next and it stops. With several lines, each tap brings the next. */
  function androidBeside(who, { pose, says }, excuse) {
    const lines = [says].flat();
    let taps = 0;
    return el("button", { type: "button", class: "bystander android", "aria-label": who === "flynn" ? "Flynn, " + POSES[pose] : "Vesper, with " + (pose === "envelope" ? "an " : "a ") + pose,
      onclick: () => { const line = lines[taps++ % (lines.length + 1)]; excuse.textContent = line ? "\u201c" + line + "\u201d" : ""; } }, picture(who + "-" + pose, ""));
  }

  function step(file, alt, heading, ...text) {
    return el("li", {}, picture(file, alt), el("h2", {}, heading), el("p", {}, ...text));
  }

  /** Where a mystery plays: its name in the menu, and the line on its card. */
  function whereOf(one) {
    const { name, country } = one.cities[0];
    if (unit(one) !== 60) return { group: "Cities", place: country.split(",")[0], line: "One day in " + country }; // "Mumbai, 1973" is Mumbai too
    const across = PLACES[one.order?.place];
    const from = one.space && /(Cloud|Cluster|Galaxy|Nebula)$/.test(name) && !name.startsWith("The ") ? "the " + name : name;
    return { group: across && !one.invented && !one.space ? "Continents and seas" : "", place: across || "Worldwide", line: "Five days " + (across ? "across " + across.replace("The ", "the ").replace("Deep", "deep") : "around the world") + ", from " + from };
  }

  const ANY = { typed: "", place: "", pressed: false };
  const sought = {}; // what the player looks for on "All mysteries" and on "The postcards". Never saved or sent

  /**
   * The search and filters above a list. `all` and `one` are what it is called, and `button` leaves out the tiles that are `done`.
   * Each tile has its item in the list, its words for the search, and the place and group of whereOf(). arrange(looking, left) follows.
   */
  function filters(tiles, { all, one, button }, arrange) {
    const typed = el("input", { id: "typed", type: "search", autocomplete: "off", oninput: () => look({ typed: typed.value }) });
    const options = (group) => [...new Set(tiles.filter((tile) => tile.group === group).map((tile) => tile.place))].sort().map((name) => el("option", { value: name }, name));
    const place = el("select", { id: "place", onchange: () => look({ place: place.value }) },
      el("option", { value: "" }, "All places"), options(""),
      ["Continents and seas", "Cities"].map((group) => tiles.some((tile) => tile.group === group) && el("optgroup", { label: group }, options(group))));
    const press = button && el("button", { type: "button", onclick: () => look({ pressed: !sought[all].pressed }) }, button);
    const found = el("p", { class: "found", role: "status", tabindex: "-1" });
    const reset = el("button", { type: "button", onclick: () => { sought[all] = ANY; fill(); found.focus({ preventScroll: true }); } }, "Show all " + all);
    function look(change) {
      const now = sought[all] = { ...ANY, ...sought[all], ...change };
      if (press) press.setAttribute("aria-pressed", now.pressed);
      for (const { item, words, done, ...tile } of tiles) {
        item.hidden = !(finds(words, now.typed) && [ANY.place, tile.place].includes(now.place) && !(now.pressed && done));
      }
      const left = tiles.filter((tile) => !tile.item.hidden).length;
      arrange(Object.keys(ANY).some((key) => now[key] !== ANY[key]), left);
      reset.hidden = left > 0;
      // With the place, or a screen reader hears nothing when the next place has as many
      const text = !left ? "No " + one + " fits that." + (now.pressed ? "" : " The thief would be pleased.")
        : (left < tiles.length ? left + " of " : "") + tiles.length + " " + all + (now.place && ", " + now.place);
      if (found.textContent !== text) found.textContent = text; // or a screen reader says it again
    }
    function fill() {
      const { [all]: now = ANY } = sought;
      typed.value = now.typed;
      place.value = now.place;
      look();
    }
    fill();
    return el("div", { class: "filters", role: "search" },
      el("div", {}, el("label", { for: "typed" }, "Search"), typed),
      el("div", {}, el("label", { for: "place" }, "Where?"), place),
      press, found, reset);
  }

  const publicCases = () => CASES.filter((one) => one.order?.who !== "link");

  const LABEL = { special: "Special edition" }; // the `edition` of a case
  const labelOf = (one) => LABEL[one.edition] && el("p", { class: "edition" }, LABEL[one.edition]);

  /** A special edition fills a whole row: a large picture, and beside it how the story begins. */
  const specialOf = (one, heading) => el("li", { class: "special" },
    el("a", { href: addressOf(keyOf(one)) },
      picture("city-" + coverOf(one), ""),
      el("div", {},
        labelOf(one),
        el(heading, {}, one.title),
        el("p", {}, one.briefing),
        el("p", {}, whereOf(one).line),
        one.cities.some((city) => city.witnesses.some((w) => w.lie)) && el("p", { class: "lies" }, "Somebody lies"),
        rankOf(one) && el("p", { class: "solved" }, "Solved: " + rankOf(one)),
        el("span", { class: "cta" }, rankOf(one) ? "Play it again" : "Take the case"))));

  /** A mystery as a picture with its title. Only what gives nothing away. */
  const tileOf = (one, heading = "h2") => one.edition ? specialOf(one, heading) : el("li", {},
    el("a", { href: addressOf(keyOf(one)) },
      picture("card-" + coverOf(one), ""),
      el(heading, {}, one.title),
      el("p", {}, whereOf(one).line),
      one.cities.some((city) => city.witnesses.some((w) => w.lie)) && el("p", { class: "lies" }, "Somebody lies"), // the briefing says so too
      rankOf(one) && el("p", { class: "solved" }, "Solved: " + rankOf(one))));

  // Nothing on the next two pages may depend on who the thief of a case is, also not for a solved one.
  function suspectsScreen() {
    document.title = "The suspects | On the Fly";
    const byName = [...people].sort((a, b) => a.name.localeCompare(b.name));
    show("suspects", el("main", { class: "page" },
      el("h1", {}, "The suspects"),
      el("p", { class: "meet" }, "Every new case picks five of these " + people.length + ". All of them have an alibi, and some have two. The one with the questions is ", el("a", { href: addressOf("flynn") }, "Flynn"), ", and the one with the money is ", el("a", { href: addressOf("vesper") }, "Vesper"), "."),
      el("ul", { class: "tiles people" }, byName.map((one) => el("li", {},
        el("a", { href: addressOf(one.id) }, picture("thief-" + one.id, ""), el("h2", {}, one.name)))))));
  }

  const traitsOf = (one) => el("dl", {}, Object.entries({ Hair: one.hair, Hobby: one.hobby, Food: one.food, Accessory: one.accessory, Home: PLACES[one.home] || "Anywhere in the world" })
    .map(([name, value]) => [el("dt", {}, name), el("dd", {}, value)]));
  const portraitOf = (one) => picture("thief-" + one.id, "A portrait with " + one.hair + " hair and " + one.accessory, "portrait");
  const facesOf = (one) => picture("faces-" + one.id, one.name + " three times: smiling, surprised and annoyed", "faces");

  /** The portrait on the page of a suspect. Each tap asks once more, and the face changes with the answer. */
  function questioned(one) {
    const answers = ["Question " + one.name.split(" ")[0], "\u201cMe?\u201d", "\u201c" + ANSWERS[people.indexOf(one) % ANSWERS.length] + "\u201d"];
    const says = el("span", {}, answers[0]);
    const other = picture("faces-" + one.id, "", "other"); // lies over the portrait, which stays until this one has loaded
    other.hidden = true;
    let face = 0;
    return el("button", { type: "button", class: "questioned", onclick: () => {
      face = (face + 1) % FACES.length;
      other.hidden = !face;
      other.style.setProperty("--face", face);
      says.textContent = answers[face];
      live.textContent = one.name + ", " + FACES[face] + (face ? ": " + answers[face] : "");
    } }, portraitOf(one), other, says);
  }

  /** Who the arrested is, over the result, so that nobody loses the result by looking. Like the pages, it says nothing about the case. */
  function openPerson(from, one) {
    const known = people.find(({ id }) => id === one.id); // an old case can have somebody else
    files.setAttribute("aria-label", "About " + one.name);
    files.replaceChildren(el("form", { method: "dialog", class: "question about" },
      el("div", { class: "files-head" }, el("h2", {}, one.name), el("button", { class: "primary" }, "Close")),
      served && known ? facesOf(one) : portraitOf(one),
      el("p", {}, one.blurb),
      traitsOf({ home: known?.home, ...one })));
    files.onclose = () => from.focus({ preventScroll: true }); // Safari does not do it after a click
    files.showModal();
  }

  function suspectScreen(one) {
    document.title = one.name + " | On the Fly";
    const cases = publicCases().filter((c) => c.suspects.some((p) => p.id === one.id)).sort((a, b) => a.title.localeCompare(b.title));
    best = { ...best, ...saved() };
    show("suspects", el("main", { class: "page" },
      el("div", { class: "person" },
        served ? questioned(one) : portraitOf(one),
        el("div", {},
          el("h1", {}, one.name),
          el("p", {}, one.blurb),
          traitsOf(one))),
      // The offline file leaves the faces out
      served && facesOf(one),
      el("h2", {}, "A suspect in"),
      cases.length > 0 && el("ul", { class: "tiles" }, cases.map((c) => tileOf(c, "h3"))),
      served && !online && el("p", {}, "Some mysteries may be missing here, because our server does not answer. Please try again in a moment."),
      !cases.length && (online || !served) && el("p", {}, "No public mystery yet. Each new case gets five of the " + people.length + " suspects, and nobody can choose which. ", askNod()),
      el("p", {}, el("a", { href: addressOf("suspects") }, "All suspects"))));
  }

  // Everything here is a line of our own. How Flynn looks is in characters/README.md. Flynn is confident, sharp and dry.
  const ANSWERED = [ // the flynn- picture and what Flynn says with that face, one after the other
    ["wave", "Question Flynn"],
    ["think", "\u201cI ask the questions here.\u201d"],
    ["phone", "\u201cSorry, I have to take this.\u201d"],
    ["frown", "\u201cVesper said what?\u201d"],
    ["tired", "\u201cNo further questions.\u201d"]
  ];
  const DUTIES = [ // the flynn- picture, what it is called, and what Flynn does there
    ["type", "Typing", "The report. Finished before the thief has unpacked."],
    ["read", "Reading", "The guidebook, again. It has more answers than the witnesses."],
    ["think", "Thinking", "Five suspects, one clue. This is also Flynn's best side."],
    ["phone", "On the phone", "Call the bureau when you are stuck. Once per chase, please."],
    ["frown", "Frowning", "Vesper is one step ahead. Flynn already knows which step."],
    ["tired", "Tired", "Somebody arrested the wrong one. Flynn is not naming names."]
  ];

  // The same for Vesper, with the vesper- pictures
  const VESPER_ANSWERED = [
    ["envelope", "Question Vesper"],
    ["hush", "\u201cNot so loud, darling.\u201d"],
    ["watch", "\u201cIs that the time? I have a meeting.\u201d"],
    ["frown", "\u201cThat is a very personal question.\u201d"],
    ["laugh", "\u201cYou thought I would confess?\u201d"],
    ["wave", "\u201cGive my love to Flynn.\u201d"]
  ];
  const VESPER_DUTIES = [
    ["hush", "Asking for silence", "You question everybody? Vesper has a word with a witness first."],
    ["watch", "Checking the time", "You skip somebody? The meeting is suddenly earlier."],
    ["cord", "Fixing the phone", "You take a wrong turn? The line to Flynn is dead. How strange."],
    ["frown", "Frowning", "You found the right route at once. Vesper had other plans."],
    ["laugh", "Caught", "It happens. Vesper is the first to applaud."],
    ["wave", "Leaving", "You came too late. Vesper never waits, but always waves."]
  ];

  /** The page of an android of ours: a picture that answers when tapped, facts, and six poses. */
  function androidPage({ id, name, looks, answered, line, facts, day, duties }, ...rest) {
    document.title = name + " | On the Fly";
    const says = el("span", {}, answered[0][1]);
    const views = answered.map(([pose], i) => {
      const view = picture(id + "-" + pose, i ? "" : looks);
      view.hidden = i > 0;
      return view;
    });
    let at = 0;
    const answer = () => {
      at = (at + 1) % answered.length;
      const [pose, words] = answered[at];
      views.forEach((view, i) => { view.hidden = i !== at; });
      says.textContent = words;
      if (at) globalThis.Score?.say(id + "-page-" + pose);
      live.textContent = name + ", " + (duties.find(([one]) => one === pose)?.[1].toLowerCase() ?? POSES[pose] ?? "smiling") + (at ? ": " + words : "");
    };
    show(id, el("main", { class: "page" },
      el("div", { class: "person" },
        el("button", { type: "button", class: "questioned", onclick: answer }, views, says),
        el("div", {},
          el("h1", {}, name),
          el("p", {}, line),
          el("dl", {}, Object.entries(facts).map(([fact, value]) => [el("dt", {}, fact), el("dd", {}, value)])))),
      el("h2", {}, day),
      el("ul", { class: "tiles duties" }, duties.map(([pose, title, text]) => el("li", {}, picture(id + "-" + pose, ""), el("h3", {}, title), el("p", {}, text)))),
      ...rest,
      served && el("p", {}, "With the sound on, " + name + " speaks. A computer made the voice, with Gemini by Google, and each line was recorded once, so nothing about you goes there."),
      el("p", {}, el("a", { href: addressOf("suspects") }, "Meet the suspects"))));
  }

  function flynnScreen() {
    androidPage({
      id: "flynn", name: "Flynn", answered: ANSWERED, duties: DUTIES, day: "A day at the bureau",
      looks: "Flynn, a mustard yellow android in a black hat and a black trench coat, waves",
      line: "The detective of this game. Kind, patient, and always one raised eyebrow ahead of you.",
      facts: {
        Job: "Detective at the desk",
        Works: "At the bureau, day and night",
        Wears: "Black hat, black trench coat, red tie",
        Secret: "A fine seam at the neck. Flynn is an android",
        Rival: el("a", { href: addressOf("vesper") }, "Vesper"),
        Alibi: "Never needed one"
      }
    },
    el("h2", {}, "Who writes the cases?"),
    el("p", {}, "Flynn brings the answers, and nod brings the mysteries. New cases are written with ", el("a", { href: "https://github.com/n8n-io/nod" }, "nod"), ", an AI agent by n8n. Flynn says thank you, and so do we. ", el("a", { href: addressOf("why-nod") }, "Why we chose nod")));
  }

  // Every sentence must be true: check it when somebody else takes over a part of a case, or nod gets a new one. nod is never drawn (docs/adr/0022), so the pictures are abstract.
  function whyNodScreen() {
    document.title = "Why nod | On the Fly";
    show("why-nod", el("main", { class: "page" },
      el("h1", {}, "Why nod"),
      el("p", { class: "lead" }, el("a", { href: "https://github.com/n8n-io/nod" }, "nod"), " is an open source AI agent by n8n. It researches our new cases and writes their stories. Thank you to everyone who builds it."),
      el("ol", { class: "tiles" },
        step("why-nod-search", "", "It looks things up",
          "nod searches the web and opens pages about the real places of a case. For each stop it brings back a surprising fact and the address of the page, so you can check it after the chase."),
        step("why-nod-write", "", "It writes the story",
          "The stolen object, the briefing, your arrival at each stop, the witnesses who saw the thief, and the endings: nod writes them around what it has read."),
        step("why-nod-finish", "", "It finishes the job",
          "nod gets one long brief. It plans its own steps, reads what it needs and saves the whole story as a file. No person steers it on the way.")),
      el("h2", {}, "When you order a case"),
      el("ul", { class: "tiles" }, [
        ["It takes your wishes", "Who is playing, what was stolen, what the facts are about and the mood: you choose, and nod fits the story to it."],
        ["It looks for a real theft", "If you want one, an AI searches for a famous theft from over 100 years ago in which nobody was badly hurt. If another AI can confirm it, nod gets it for the story, and you read what really happened after you win."],
        ["It lets you watch", "While nod works, you see live when it searches, reads or thinks. You can open its thoughts too, but they spoil the case."]
      ].map(([heading, text]) => el("li", {}, el("h3", {}, heading), el("p", {}, text)))),
      el("h2", {}, "Why an agent, and not only a model?"),
      el("p", {}, "A model alone writes from what it remembers. nod has a browser and can go and look. It is also open source, so it runs on our own server, with the model we choose."),
      el("h2", {}, "Who does the rest?"),
      el("p", {}, "In most new cases our code picks the route, and another AI model words the clues about it and corrects what our checks find. Our code also picks the thief. An AI from another company tests each case, and one more paints the pictures. ", el("a", { href: addressOf("how") }, "How it works")),
      el("p", {}, "On the Fly is an independent project. n8n does not run or endorse it."),
      online && el("p", {}, askNod({ class: "cta" }, "Have nod write yours"))));
  }

  function vesperScreen() {
    best = { ...best, ...saved() };
    const mastered = Object.values(best).includes(RANKS.length - 1);
    androidPage({
      id: "vesper", name: "Vesper", answered: VESPER_ANSWERED, duties: VESPER_DUTIES, day: "How Vesper plays",
      looks: "Vesper, a cream android with a navy bob, a cream streak in the hair and a navy coat, holds up an envelope",
      line: "The buyer every thief wants to meet. Charming, amused, and usually gone when you arrive.",
      facts: {
        Job: "Buys what others steal",
        Works: "In the evening, by appointment",
        Wears: "Navy coat, mustard lining, one gold star",
        Secret: "A fine seam at the neck. Vesper is an android too",
        Rival: el("a", { href: addressOf("flynn") }, "Flynn"),
        Alibi: "Several, all of them lovely"
      }
    },
    el("h2", {}, "Play against Vesper"),
    el("p", {}, "In Vesper mode, a beta, the buyer fights back. Vesper answers how you play with a move at three stops, but never changes a clue. " +
        (mastered ? "Every case you have solved as chief inspector offers it on its briefing." : "Solve a case as chief inspector, and its briefing offers it.")),
    el("p", {}, el("a", { href: addressOf("mysteries") }, "Choose a case")));
  }

  const folded = new Set(); // the groups of postcards that the player closed. Never saved

  /** A row for each mystery with postcards this browser has earned. The others share one shelf, each with its first place. All of them fold. */
  function postcardsScreen() {
    document.title = "The postcards | On the Fly";
    best = { ...best, ...saved() };
    readPlaces();
    const card = (one, postcard, view) => el("button", { type: "button", onclick: (event) => openPostcard(event.currentTarget, one, postcard) }, view, postcard[0]);
    const cityCard = (one, city) => {
      const view = picture("card-" + city.id, "");
      const button = card(one, cityPostcard(city), view);
      view.firstChild.addEventListener("error", () => button.parentNode.remove());
      return button;
    };
    const flynnCard = (one) => card(one, quipPostcard(one),
      el("span", { class: "quip", style: "background: var(--" + quipColours(one)[0] + "); color: var(--" + quipColours(one)[1] + ")" }, "\u201C" + quip(one) + "\u201D"));
    /** Looking for something opens every group. Afterwards the closed ones close again. */
    let looking = false;
    const group = (id, look, name, note, ...kids) => {
      const node = el("details", { class: "gallery" + look, open: true },
        el("summary", { onclick: () => { if (!looking) folded[node.open ? "add" : "delete"](id); } }, el("h2", {}, name), note && el("span", {}, note)), ...kids);
      return node;
    };
    // Only names on the page. A search must not tell of a place that was not reached.
    const tileFor = (one, city, done, ...more) => ({ ...whereOf(one), words: one.title + " " + city.name, done, item: el("li", {}, cityCard(one, city), ...more) });
    const row = (one) => {
      const got = reachedIn(one), left = one.cities.length - got;
      const tiles = one.cities.slice(0, got).map((city) => tileFor(one, city, !left));
      const flynn = el("li", {}, flynnCard(one)); // it stays with the whole row
      return { id: keyOf(one), tiles, flynn, node: group(keyOf(one), "", one.title, left > 0 && left + " missing",
        el("ul", {}, tiles.map((tile) => tile.item), flynn),
        left > 0 && el("p", {}, el("a", { href: addressOf(keyOf(one)) }, "Play it again", el("span", { class: "sr" }, " " + one.title)))) };
    };
    const mysteries = (number) => number + (number === 1 ? " mystery" : " mysteries");
    const shelf = (cases) => {
      // The first place is no secret: the briefing names it
      const tiles = cases.map((one) => tileFor(one, one.cities[0], false, el("a", { href: addressOf(keyOf(one)) }, el("span", { class: "sr" }, "Play "), one.title)));
      return { id: "shelf", tiles, node: group("shelf", " to-collect", "Still to collect", mysteries(cases.length),
        el("p", {}, "The first postcard is on the house."), el("ul", {}, tiles.map((tile) => tile.item))) };
    };
    const absent = el("p", { hidden: !served || online }, "Some postcards may be missing here, because our server does not answer. Please try again in a moment.");
    const intro = el("p", { class: "meet" });
    const list = el("div");
    let drawn = "";
    const draw = () => {
      const cases = CASES.filter((one) => one.order?.who !== "link" || reachedIn(one) || mine.some((job) => job.id === keyOf(one)))
        .sort((a, b) => madeAt(b) - madeAt(a));
      const now = cases.map(keyOf).join();
      if (now === drawn) return; // whoever reads it keeps their place
      drawn = now;
      const played = cases.filter(reachedIn), others = cases.filter((one) => !reachedIn(one));
      intro.textContent = played.length
        ? played.reduce((sum, one) => sum + reachedIn(one), 0) + " collected, from " + mysteries(played.length) + "."
        : "Finish a chase, or give it up, and every place you reached leaves you a postcard.";
      const groups = [...played.map(row), ...(others.length ? [shelf(others)] : [])];
      const tiles = groups.flatMap((one) => one.tiles);
      const arrange = (searching) => {
        looking = searching;
        for (const { id, tiles: own, flynn, node } of groups) {
          node.hidden = own.every((tile) => tile.item.hidden);
          if (flynn) flynn.hidden = own.some((tile) => tile.item.hidden);
          node.open = looking || !folded.has(id);
        }
      };
      arrange(false);
      const was = list.contains(document.activeElement) && document.activeElement.id;
      list.replaceChildren(...(tiles.length > 3 ? [filters(tiles, { all: "postcards", one: "postcard", button: tiles.some((tile) => tile.done) && "Some missing" }, arrange)] : []),
        ...groups.map((one) => one.node));
      if (was) document.getElementById(was)?.focus({ preventScroll: true }); // a late case does not stop anyone who types
    };
    draw();
    show("postcards", el("main", { class: "page" }, el("h1", {}, "The postcards"), intro, absent, list));
    redraw = draw;
    // Cases that were played from somebody else's link are not in any list
    const others = Object.keys(places).filter((id) => served && isId(id) && !CASES.some((one) => keyOf(one) === id));
    Promise.all(others.map((id) => api("case/" + id).then(add).catch(() => { absent.hidden = false; }))).then(draw);
  }

  /** One postcard, large, to download or share. */
  function openPostcard(from, one, [name, what, load]) {
    const item = postcardItem(one, [name, what, load], () => { item.replaceWith(el("p", {}, "This postcard could not be drawn.")); });
    files.setAttribute("aria-label", "Postcard: " + name);
    files.replaceChildren(el("form", { method: "dialog", class: "question" },
      el("div", { class: "files-head" }, el("h2", {}, name), el("button", { class: "primary" }, "Close")),
      el("ul", { class: "postcards large" }, item)));
    files.onclose = () => from.focus({ preventScroll: true }); // Safari does not do it after a click
    files.showModal();
  }

  // The soundtracks as files to keep, with small covers, and how many megabytes each is. music/make.py makes them.
  const TAKE_HOME = "assets/take-home-";
  const MEGABYTES = { title: 4.0, trio: 4.0, noir: 6.0, trumpet: 6.2, space: 4.8, marine: 5.0, clock: 4.0, heels: 4.1, bombay: 4.1, dreams: 5.9, personal: 5.6 };
  const ALBUM = "https://files.onthefly.cc/on-the-fly-soundtrack.zip"; // all of them, at Cloudflare. music/album.py makes it

  function takeHomeScreen() {
    document.title = "The soundtrack | On the Fly";
    const score = globalThis.Score; // missing in a browser that cannot make music
    const rows = [];
    const lists = (score?.moods || []).map(([mood, tracks]) => el("details", { class: "mood", open: true }, el("summary", {}, el("h2", {}, mood)), el("ul", { class: "tracks" }, tracks.map(([id, { name, about }]) => {
      const button = el("button", { type: "button", onclick: () => (score.playing && score.track === id ? score.setMusic(false) : score.choose(id)) });
      rows.push({ id, name, button });
      return el("li", {},
        el("img", { src: TAKE_HOME + id + ".webp", alt: "", width: 240, height: 240 }),
        el("div", {}, el("h3", {}, name), el("p", {}, about)),
        el("div", {}, button,
          el("a", { href: TAKE_HOME + id + ".mp3", download: "On the Fly - " + name + ".mp3" }, "Download", el("span", { class: "sr" }, " " + name), " (MP3, " + MEGABYTES[id] + " MB)")));
    }))));
    show("take-home", el("main", { class: "page" },
      el("h1", {}, "The soundtrack"),
      el("p", { class: "meet" }, "The music of the game, free to keep. Put a file on repeat, and it goes on and on: its end fits its start. Only the title track has an ending, because somebody gets arrested. \u201cPlay\u201d here also makes a track your soundtrack in the game."),
      el("p", { class: "album" }, el("a", { href: ALBUM }, "Download all eleven as one album (ZIP, 54 MB)"), " Listen from the first to the last, and they tell the story of a case."),
      ...lists,
      el("p", {}, "Every place you reach in a chase leaves you something to keep, too: ", el("a", { href: addressOf("postcards") }, "see the postcards"), "."),
      // The licence of the recordings asks for this. music/CREDITS.md has all of it.
      el("p", { class: "credits" }, "All tunes are our own. Seven of them are played with recorded notes: saxophone and guitar by Karoryfer and flute from VSO2, out of ",
        el("a", { href: "https://github.com/nbrosowsky/tonejs-instruments" }, "tonejs-instruments"), " by Nicholaus P. Brosowsky (",
        el("a", { href: "https://creativecommons.org/licenses/by/3.0/" }, "CC BY 3.0"), ", changed), and the band from FluidR3 by Frank Wen (",
        el("a", { href: "https://github.com/darth-dodo/on-the-fly/blob/main/music/CREDITS.md" }, "MIT licence"), ").")));
    redrawMusic = () => rows.forEach(({ id, name, button }) => {
      const plays = score.playing && score.track === id;
      button.replaceChildren(plays ? "Stop" : "Play", el("span", { class: "sr" }, " " + name));
    });
    redrawMusic();
  }

  // The video is at Cloudflare like the album, and not in the repo. Its words are on the screen too, so it has no captions of its own.
  const TOUR = "https://files.onthefly.cc/on-the-fly-tour-2.mp4";

  function tourScreen() {
    document.title = "The tour | On the Fly";
    const absent = el("p", { hidden: true }, "The video did not load. Please try again in a moment.");
    show("tour", el("main", { class: "page" },
      el("h1", {}, "The tour"),
      el("p", { class: "meet" }, "Flynn shows you around the game. Turn the sound on, Flynn has a lot to say."),
      // Nothing of the video loads before it is pressed. The music of the game stops, or both would play at once.
      el("video", {
        src: TOUR, poster: "assets/share-tour.webp", controls: true, playsInline: true, preload: "none", width: 1200, height: 675, "aria-label": "The tour of On the Fly",
        onplay: () => { if (globalThis.Score?.playing) globalThis.Score.setMusic(false); },
        onerror: () => { absent.hidden = false; }
      }),
      absent,
      el("p", {}, el("a", { class: "cta", href: addressOf("home") }, "Play a mystery")),
      el("p", { class: "meet" }, "Would you rather read? ", el("a", { href: addressOf("how") }, "How it works"), " and ", el("a", { href: addressOf("why-nod") }, "Why nod"), " tell the rest."),
      el("p", { class: "credits" }, "The music is from ", el("a", { href: addressOf("take-home") }, "our soundtrack"), ", where its recordings are credited. The voice is made by a computer.")));
  }

  function mysteriesScreen() {
    document.title = "All mysteries | On the Fly";
    const chosen = publicCases();
    best = { ...best, ...saved() };
    const solved = chosen.filter(rankOf).length;
    const list = el("ul");
    const yours = el("section", { class: "yours" }, el("h2", {}, "Your cases"), list,
      el("p", {}, "Only this browser shows them. Anyone you send a link to can play that case."));
    let rows = new Map(); // case id to what its row says, and the row
    const draw = () => {
      const was = document.activeElement;
      const row = list.contains(was) && was.closest("li").dataset.id;
      const old = rows;
      rows = new Map(mine.map((job) => {
        const says = JSON.stringify([job.status, job.ahead, job.title]);
        return [job.id, old.get(job.id)?.says === says ? old.get(job.id) : { says, item: yourCase(job) }];
      }));
      yours.hidden = !mine.length;
      if (rows.size === old.size && [...rows].every(([id, one]) => one === old.get(id))) return;
      list.replaceChildren(...[...rows.values()].map((one) => one.item));
      // The keyboard stays on its row, or on the one that took its place.
      const next = rows.get(row) || [...rows.values()][[...old.keys()].indexOf(row)];
      if (row) (was.isConnected ? was : next?.item.querySelector("a, button"))?.focus({ preventScroll: true });
    };
    draw();
    const shelves = shelve(chosen).map((shelf) => {
      const { name, line, page: address, cases } = shelf;
      const tiles = cases.map((one) => {
        const where = whereOf(one);
        // Only words on the card. Anything else in the case could give it away.
        return { ...where, words: one.title + " " + where.line, done: !!rankOf(one), item: tileOf(one, "h3") };
      });
      const row = el("ul", { class: "tiles" }, tiles.map((tile) => tile.item));
      return { tiles, row, section: el("section", { class: "shelf" + (cases[0].edition ? " beyond" : "") }, el("h2", {}, address ? el("a", { href: addressOf(address) }, name) : name),
        el("p", {}, line, address && shareShelf(shelf)), row) };
    });
    const tiles = shelves.flatMap((shelf) => shelf.tiles);
    const fitting = el("ul", { class: "tiles" });
    const results = el("section", { hidden: true }, el("h2", {}, "What fits"), fitting);
    /** On the shelves, or in one list while somebody looks for something. */
    const arrange = (looking, left) => {
      results.hidden = !looking || !left;
      for (const shelf of shelves) {
        shelf.section.hidden = looking;
        (looking ? fitting : shelf.row).append(...shelf.tiles.map((tile) => tile.item));
      }
    };
    show("mysteries",
      el("main", { class: "page" },
        el("h1", {}, "All mysteries"),
        solved > 0 && el("p", { class: "solved" }, solved + " of " + chosen.length + " solved"),
        served && !online && el("p", {}, "Some mysteries may be missing here, because our server does not answer. Please try again in a moment."),
        el("p", { class: "meet" }, todaysCase() && el("a", { href: addressOf("daily") }, "Today's mystery"), el("a", { href: addressOf("suspects") }, "Meet the suspects"), el("a", { href: addressOf("postcards") }, "See the postcards")),
        yours,
        tiles.length > 3 && filters(tiles, { all: "mysteries", one: "mystery", button: solved > 0 && "Not solved yet" }, arrange), // three fill one row on a laptop, and need no search
        results, shelves.map((shelf) => shelf.section)),
      online && el("section", { class: "band" },
        el("div", { class: "page more" },
          el("h2", {}, "Played them all? nod can write another."),
          askNod({ class: "cta" }))));
    redraw = draw;
  }

  /** "Share" for a shelf. The friend gets a dare and its page, and nothing about its stories. */
  const shareShelf = ({ name, page, cases }, look = "quiet") => served && el("button", {
    type: "button", class: look,
    onclick: (event) => send(event.currentTarget, {
      text: `"${name}": ` + (cases.length > 1 ? cases.length + " mysteries, and every thief has a head start. Can you catch them all?" : "one mystery, and the thief has a head start. Can you catch them?"),
      url: linkTo(page),
    }),
  }, "Share", el("span", { class: "sr" }, " " + name));

  const shelfAt = () => SHELVES.map(([name]) => name).find((name) => shelfPage(name) === page());
  /** One shelf on a page of its own, for a link to it. */
  function shelfScreen(name) {
    const shelf = shelve(publicCases()).find((one) => one.name === name);
    if (!shelf) { mysteriesScreen(); return; } // the server did not answer, or its last story left the site
    document.title = name + " | On the Fly";
    best = { ...best, ...saved() };
    const solved = shelf.cases.filter(rankOf).length;
    show("shelf", el("main", { class: "page" },
      el("h1", {}, name),
      solved > 0 && el("p", { class: "solved" }, solved + " of " + shelf.cases.length + " solved"),
      el("p", { class: "meet" }, shelf.line),
      el("p", { class: "buttons" }, shareShelf(shelf, "")),
      el("ul", { class: "tiles" }, shelf.cases.map((one) => tileOf(one))),
      el("p", { class: "rest-of-them" }, el("a", { href: addressOf("mysteries") }, "See all " + publicCases().length + " mysteries"))));
  }

  /** One square for each stop. The words beside it say the same. */
  const marksRow = (marks) => el("span", { class: "marks", "aria-hidden": "true" }, marks.map((mark) => el("i", { class: mark })));
  const shareDaily = (one, result) => (event) => send(event.currentTarget, { text: dailyText(one, result), url: linkTo("daily") });

  function dailyScreen() {
    const one = todaysCase();
    if (!one) { if (served && !online) lostScreen(); else mysteriesScreen(); return; }
    const day = today();
    const kept = keptDaily();
    const result = kept?.day === day && kept;
    best = { ...best, ...saved() };
    document.title = "The daily mystery | On the Fly";
    show("daily", el("main", { class: "page" },
      el("h1", {}, "The daily mystery"),
      el("p", { class: "meet" }, dayText(day) + ". One mystery a day, the same for everyone. The next one comes at midnight."),
      el("div", { class: "person" },
        picture("city-" + coverOf(one), ""),
        el("div", {},
          el("h2", {}, one.title),
          result ? [
            el("p", {}, marksRow(result.marks), dailyWords(result)),
            el("div", { class: "buttons" },
              el("button", { type: "button", class: "cta", onclick: shareDaily(one, result) }, "Share your result"),
              el("a", { href: addressOf(keyOf(one)) }, "Play again")),
            el("p", { class: "small" }, "Playing again does not change today's result."),
          ] : [
            el("p", {}, one.briefing),
            el("p", {}, "Your first finished chase today counts, and then you can share how it went. It gives nothing away." +
              (rankOf(one) ? " You have solved this one before, so you know more than most." : "")),
            el("div", { class: "buttons" }, el("a", { class: "cta", href: addressOf(keyOf(one)) }, "Take today's case")),
          ])),
      el("p", { class: "rest-of-them" }, el("a", { href: addressOf("mysteries") }, "See all " + publicCases().length + " mysteries"))));
    timer = setInterval(() => { if (today() !== day) dailyScreen(); }, 30_000); // midnight
  }

  const linkTo = (id) => new URL(id, location.href).href;

  async function copy(button, text) {
    live.textContent = "";
    try {
      await navigator.clipboard.writeText(text);
      button.firstChild.data = live.textContent = "Link copied";
    } catch { prompt("Copy this", text); }
  }

  // What a friend who never heard of the game reads below every shared text
  const ABOUT = "On the Fly: free detective mysteries, written by an AI agent. Question witnesses, follow the clues and name the thief.";

  /** Opens the device's share menu. False when there is none or it fails, true also when the player closes it. */
  async function shareMenu(data) {
    if (!navigator.share) return false;
    try { await navigator.share(data); return true; } catch (error) { return ["AbortError", "InvalidStateError"].includes(error.name); }
  }

  /** Shares a text, what the game is, and a link. Without a share menu the button copies them. */
  async function send(button, { text, url }) {
    const words = text + "\n\n" + ABOUT;
    if (!await shareMenu({ text: words, url })) await copy(button, words + "\n\n" + url);
  }

  /** Never names the thief: the friend still has to find out. */
  function share({ currentTarget }) {
    const text = state.status === "won"
      ? "Case closed: I solved " + C.title + (isLate(C, state) ? ", but " + buyerName() + " got away" : " and caught " + buyerName() + " too") + ". My rank: " + RANKS[rank(C, state)] + ". Can you " + (rank(C, state) === 3 ? "match it?" : "beat it?")
      : "The thief in " + C.title + " got away from me. Can you catch them?";
    return send(currentTarget, { text, url: linkTo(keyOf(C)) });
  }

  // The names in the menu of story.html
  const PLACES = {
    africa: "Africa", asia: "Asia", europe: "Europe", "north-america": "North America", oceania: "Oceania", "south-america": "South America",
    mediterranean: "The Mediterranean",
    mumbai: "Mumbai", berlin: "Berlin",
    "inner-planets": "The inner planets", "outer-planets": "The outer planets", "deep-space": "Deep space", space: "Earth and space", // hidden there, see story.js
  };

  function yourCase(job) {
    const place = PLACES[job.place] || "Worldwide";
    const name = job.title || "A new case, " + place;
    const link = (href, text, onclick) => el("a", { href, onclick }, text, el("span", { class: "sr" }, " " + name));
    const line = el("p");
    const [status, ...actions] = {
      queued: () => [job.ahead ? job.ahead + " ahead of yours" : "Next in the queue", link("story?case=" + job.id, "Watch")],
      running: () => ["Being written", link("story?case=" + job.id, "Watch")],
      done: () => ["Ready, " + place, link(addressOf(job.id), "Play"),
        el("button", { type: "button", onclick: (event) => copy(event.currentTarget, linkTo(job.id)) }, "Copy link", el("span", { class: "sr" }, " " + name))],
      failed: () => ["Could not be written", el("button", { type: "button", onclick: () => tryAgain(job, line) }, "Try again", el("span", { class: "sr" }, " " + name))],
      unknown: () => ["No answer from the server. Trying again"],
    }[job.status]();
    line.textContent = status;
    return el("li", { "data-id": job.id }, el("div", {}, el("h3", {}, name), line), el("span", {}, actions));
  }

  /** Tells the server that an order comes from a device of the owner. story.js saves it. */
  const device = () => {
    try { return { "X-Order-Device": localStorage.getItem("device") || "" }; } catch { return {}; } // storage blocked
  };

  const sending = new Set(); // failed cases being ordered again, because a double tap must not pay for two
  /**
   * Orders a failed case again with the same choices. Only when the server has accepted it does the new one take its place.
   * `line` says how it goes. With `watch`, the page where nod writes opens, unless the player has moved on.
   */
  async function tryAgain(job, line, watch) {
    if (sending.has(job.id)) return;
    if (!orderedIds().includes(job.id)) return void refresh(); // another tab did it already
    const say = (text) => { if (line.isConnected) live.textContent = line.textContent = text; };
    const { players, place, start, loot, theft, subject, mood } = job;
    sending.add(job.id);
    say("Sending your order.");
    let answer;
    try {
      const response = await fetch("api/new", {
        method: "POST", headers: { "X-New-Case": "1", "Content-Type": "application/json", ...device() },
        body: JSON.stringify({ players, place, start, loot, theft, subject, mood }),
      });
      answer = await response.json();
    } catch {
      return say("The connection dropped, so nod may already be writing your case. Trying again could order a second one.");
    } finally { sending.delete(job.id); }
    if (answer.check) return void location.assign("story?case=" + job.id); // Cloudflare's check is only on that page
    if (!answer.id) {
      const from = answer.again && new Date(answer.again).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
      return say(answer.error + (from ? ` New ones are possible from ${from}.` : ""));
    }
    try {
      const ids = orderedIds().map((id) => id === job.id ? answer.id : id);
      localStorage.setItem("following", answer.id);
      localStorage.setItem("ordered", JSON.stringify(Object.fromEntries(ids.map((id) => [id, id]))));
    } catch { /* storage full: this page still shows it */ }
    setWaiting(job.id, false);
    setWaiting(answer.id, true);
    if (watch && line.isConnected) return void location.assign("story?case=" + answer.id);
    say("Ordered again.");
    await asking; // it may still bring the old list
    mine = mine.map((one) => one.id === job.id ? answer : one);
    redraw?.();
    tell();
  }

  /** Remembers that this browser saw a case being written, until its end has been opened or closed. story.js does too. */
  function setWaiting(id, waiting) {
    try {
      if (waiting) localStorage.setItem("waiting-" + id, "1"); else localStorage.removeItem("waiting-" + id);
    } catch { /* storage blocked */ }
  }
  const isNews = (job) => {
    try { return !busy(job) && !!localStorage.getItem("waiting-" + job.id); } catch { return false; }
  };

  let started = false; // a new release waits until the cases are known, because a finished one comes first
  let beenHere = false; // before this page. From before the game remembered releases, anything it kept will do
  try { beenHere = localStorage.length > 0; } catch { /* storage blocked */ }
  /** Remembers that this browser knows the newest release: it was told, it is on "What's new", or this is its first visit. */
  const knowsRelease = () => { try { localStorage.setItem("release", WHATS_NEW[0].version); } catch { /* storage blocked */ } };
  if (served && !beenHere) knowsRelease();
  /** The newest release, if this browser has not been told about it. One that knows a release this page does not is ahead of it. */
  function newRelease() {
    if (!served || !started) return;
    try {
      const known = localStorage.getItem("release");
      if (known ? WHATS_NEW.findIndex((one) => one.version === known) > 0 : beenHere) return { id: "release", release: WHATS_NEW[0].name };
    } catch { /* storage blocked: it could not be closed for good */ }
  }

  const said = new Set(); // read out once, however many screens the bar stays for
  let onBar; // the case on the bar, or "release"
  /** Says which cases are ready or have failed, and then that there is a new release, but never during a chase. */
  function tell() {
    const screen = document.body.dataset.screen;
    const chase = ["city", "travel", "wrong", "liar"].includes(screen);
    const found = chase ? [] : mine.filter(isNews);
    const text = (job) => job.release ? "New release: " + job.release : job.status === "done" ? "Your case is ready: " + job.title : "Your case could not be written";
    // "All mysteries" already shows the cases in the list. One at a time, and a second one does not replace the first.
    const job = (screen === "mysteries" ? undefined : found.find((one) => one.id === onBar) || found[0]) || (chase ? undefined : newRelease());
    const fresh = [...new Set([...found, job])].filter((one) => one && !said.has(one.id));
    fresh.forEach((one) => said.add(one.id));
    if (fresh.length) live.textContent = fresh.map(text).join(". ");
    if (job?.id === onBar) return;
    onBar = job?.id;
    const top = app.getBoundingClientRect().top;
    news.hidden = !job;
    const line = job && el("p", {}, marked(text(job)));
    news.replaceChildren(...(job ? [el("div", {},
      line,
      el("span", {}, job.release ? el("a", { href: addressOf("whats-new") }, "See what's new")
        : job.status === "done" ? el("a", { href: addressOf(job.id), onclick: () => { if (!served && page() === job.id) route(); } }, "Play") // the address may not change
        : el("button", { type: "button", class: "main", onclick: () => tryAgain(job, line, true) }, "Try again"),
      el("button", { type: "button", onclick: () => {
        if (job.release) knowsRelease(); else setWaiting(job.id, false);
        tell();
        app.querySelector("h1").focus({ preventScroll: true });
      } }, "Close")))] : []));
    // Someone reading further down keeps their place.
    if (top < 0) window.scrollBy(0, app.getBoundingClientRect().top - top);
  }

  function titleScreen() {
    document.title = C.title + " | On the Fly";
    const twist = TWISTS[C.twist];
    const kept = resume(C, keptChase());
    const isOpen = todaysCase() === C && keptDaily()?.day !== today(); // today's daily mystery, not finished yet
    // The day it starts on counts, also when it ends after midnight
    const begin = () => { state = { ...newGame(C), daily: todaysCase() === C ? today() : null }; counted.clear(); count("started"); cityScreen(); };
    const beginVesper = () => { state = newGame(C, true); counted.clear(); count("started"); count("vesper"); cityScreen(); };
    const goOn = () => { state = kept; counted.clear(); cityScreen(); }; // it was counted when it started
    show("title",
      el("main", { class: "home" },
        el("section", { class: "poster title-poster" },
          picture("city-" + coverOf(C), ""),
          el("div", { class: "title-words" },
            labelOf(C),
            el("h1", {}, C.title),
            kept && el("div", { class: "kept" },
              el("p", {}, "You are at stop " + (kept.city + 1) + " of " + C.cities.length + ", " + C.cities[kept.city].name + ". It is " + clockText(C, kept.hours) + ". " + buyerText(kept)),
              el("div", { class: "buttons" },
                el("button", { class: "primary", onclick: goOn }, "Continue your chase"),
                el("button", { onclick: begin }, "Start over"))),
            el("p", { class: "stolen" }, "Stolen: " + C.stolen),
            el("p", {}, C.briefing),
            isOpen && el("p", {}, el("b", {}, "This is today's daily mystery."), " Your first finished chase counts."),
            twist && el("p", {}, twist),
            el("p", { class: "deadline" },
              (kept ? "" : "It is " + clockText(C, 0) + ". ") + "The thief meets " + (kept?.vesper ? "Vesper, the buyer," : "a buyer") + " on " + clockText(C, meeting(C, kept)) +
              ". Be there by then and you catch them both. Come later and you can still catch the thief, until the trail goes cold on " +
              clockText(C, C.hoursAllowed) + "."),
            !kept && el("div", { class: "buttons" },
              el("button", { class: "primary", onclick: begin }, "Take the case")))),
        // Only for a case this player has solved as chief inspector. Not before the daily mystery has counted: it is the same for everyone.
        isMastered(C) && !isOpen && el("section", { class: "vesper-mode" },
          picture("vesper", "Vesper, an android with a navy bob, a cream streak in the hair and a raised eyebrow, holds up an envelope"),
          el("h2", {}, "Vesper mode ", el("small", {}, "Beta")),
          el("p", {}, "The buyer has a name: ", el("a", { href: addressOf("vesper") }, "Vesper"), ", an android like Flynn, charming and always a step ahead. At three stops Vesper makes a move against you: warns a witness, brings the meeting forward, or cuts your line to Flynn. Which one depends on how you played the stop before."),
          el("p", {}, "Take the right route at the first try and you win back " + hoursText(WON_BACK) + ". Vesper never changes a clue, and the thief can still be caught until the trail goes cold." +
            (served ? " With the sound on, you hear Vesper, in a voice made by a computer." : "")),
          el("button", { onclick: beginVesper }, kept ? "Start over against Vesper" : "Play against Vesper")),
        el("section", {},
          el("h2", {}, "How to play"),
          el("ol", { class: "howto" },
            el("li", {}, el("b", {}, "Ask around"), "Some witnesses know the way, some saw the thief. Every question costs time. Ask them all and you miss the buyer."),
            el("li", {}, el("b", {}, "Follow the trail"), C.words?.pick || "Pick the right flight. A wrong turn costs you the trip there and back."),
            el("li", {}, el("b", {}, "Name the thief"), "Name your suspect on the warrant before you make the arrest.")))));
  }

  function timeBar() {
    const left = hoursLeft(C, state);
    const urgent = isUrgent(C, state);
    const late = isLate(C, state);
    const percent = (h) => (100 * h) / C.hoursAllowed + "%";
    const days = [];
    for (let from = 0; from < C.hoursAllowed;) {
      const local = unit(C) !== 60; // a one-day chase marks every second hour instead of each day
      const to = Math.min(C.hoursAllowed, from + (local ? 120 / unit(C) : 24 - ((C.startHour + from) % 24)));
      days.push(el("span", { style: "width:" + percent(to - from) }, local ? clockText(C, from).slice(-5) : clockText(C, from).slice(0, 3)));
      from = to;
    }
    return el("header", { class: "clock" + (urgent ? " urgent" : "") },
      el("p", { class: "now" }, clockText(C, state.hours)),
      el("p", { class: "left" },
        el("strong", {}, hoursText(late ? left : meeting(C, state) - state.hours)), " ",
        el("span", {}, late ? (state.vesper ? "left, Vesper gone" : "left, buyer gone") : "to " + buyerName())),
      el("div", { class: "bar", "aria-hidden": "true" },
        el("div", { class: "track" },
          el("i", { class: "used", style: "width:" + percent(state.hours) }),
          el("i", { class: "ghost", style: "left:" + percent(state.hours) }),
          el("i", { class: "buyer", style: "left:" + percent(meeting(C, state)) })),
        el("div", { class: "days" }, days)));
  }

  // Hovering or focusing a choice shows its cost on the time bar.
  function costPreview(hours) {
    const set = (h) => () => {
      const ghost = app.querySelector(".ghost");
      if (ghost) ghost.style.width = (100 * Math.min(h, hoursLeft(C, state))) / C.hoursAllowed + "%";
    };
    return { onpointerenter: set(hours), onfocus: set(hours), onpointerleave: set(0), onblur: set(0) };
  }

  function costLabel(hours) {
    return el("span", { class: "cost" }, hoursText(hours),
      hours >= hoursLeft(C, state) ? el("em", {}, " Past the deadline")
        : !isLate(C, state) && state.hours + hours > meeting(C, state) && el("em", {}, " Misses " + buyerName()));
  }

  const buyerName = (s = state) => s.vesper ? "Vesper" : "the buyer";
  const buyerText = (s = state) => isLate(C, s) ? (s.vesper ? "Vesper" : "The buyer") + " is gone, but you still have " + hoursText(hoursLeft(C, s)) + " to catch the thief."
    : hoursText(meeting(C, s) - s.hours) + " to " + buyerName(s) + ".";

  // What Vesper writes, one line for each stop where there is a move. Fixed texts, so they never hint at anything.
  const NOTES_FROM_VESPER = {
    hush: ["You ask everybody everything. I asked first.", "Such a thorough detective. I had a word ahead of you.", "People here have become shy. I wonder why."],
    rush: ["You travel light. So do I.", "You skipped someone. I skipped lunch.", "I never liked waiting. Let us say earlier."],
    cut: ["You looked lost. Nobody will be picking up.", "Wrong turn? Do not call Flynn about it.", "The line is quiet tonight. You are welcome."],
  };
  /** What Vesper has just done: the note, and what it means for the player in plain words. */
  function vesperNews() {
    if (!state.vesper || state.city === 0) return null;
    const move = vesperHere(state);
    if (isLate(C, state) && !move) return { pose: "wave", effect: "Vesper did not wait for you. You can still catch the thief." };
    const won = state.vesper.find((one) => one.city === state.city - 1)?.beaten && "The right route at the first try: you win back " + hoursText(WON_BACK) + ".";
    if (!move) return { won, pose: won ? "frown" : "envelope", effect: "The thief is here, and Vesper is on the way. There are no more moves." };
    const now = clockText(C, meeting(C, state));
    const lines = NOTES_FROM_VESPER[move.kind], n = state.city <= lines.length ? state.city : 1;
    return { won, pose: { hush: "hush", rush: "watch", cut: "cord" }[move.kind], says: lines[n - 1], voice: "vesper-" + move.kind + "-" + "abc"[n - 1], effect: {
      hush: () => "Vesper warned a witness, the " + inText(C.cities[state.city].witnesses[move.witness].role) + ". That question takes " + hoursText(GRIP) + " longer.",
      rush: () => "The meeting is " + hoursText(GRIP) + " earlier. It is now on " + now + ".",
      cut: () => "You cannot phone the bureau at this stop.",
    }[move.kind]() };
  }
  function vesperNote() {
    const move = vesperNews();
    return move && el("section", { class: "vesper", "aria-label": "Vesper" },
      picture("vesper-" + move.pose, ""),
      el("div", {},
        move.says && [el("h2", {}, "A note from Vesper"), el("blockquote", {}, move.says)],
        el("p", {}, move.won && move.won + " ", el("b", {}, move.effect))));
  }

  function trailList() {
    return el("ol", { class: "trail" },
      state.trail.map((stop) => el("li", { class: stop.wrong ? "wrong" : "" },
        el("b", {}, stop.name),
        el("small", {}, (stop.wrong ? "Wrong turn, back " : "") + clockText(C, stop.at).replace(/^(...)\S*/, "$1")))),
      state.status === "playing" && !canArrest(C, state) &&
        [el("li", { class: "next" }, el("b", {}, "?"), el("small", {}, "Where next?")),
          // One dot for each stop after the next, so a player sees how much of the chase is left.
          C.cities.slice(state.city + 2).map(() => el("li", { class: "later", "aria-hidden": "true" }))]);
  }

  function noteList() {
    if (!state.notes.length) return el("p", { class: "empty" }, "No clues yet. Ask a witness.");
    const cities = [...new Set(state.notes.map((n) => n.city))];
    return el("div", { class: "notes" }, cities.map((city) => [
      el("h3", {}, city),
      el("ul", {}, state.notes.filter((n) => n.city === city).map((n) =>
        el("li", {}, el("b", {}, n.role + ": "), n.says))),
    ]));
  }

  function witnessCard(witness, index) {
    if (wasAsked(C, state, index)) {
      return el("li", { class: "witness asked", id: "witness-" + index, tabindex: "-1" },
        el("b", {}, witness.role), el("blockquote", {}, witness.says));
    }
    return el("li", { class: "witness" },
      el("button", { ...costPreview(askHours(C, state, index)), onclick: () => onAsk(index) },
        el("span", {}, el("small", {}, witness.kind === "person" ? "Saw the thief" : canArrest(C, state) ? "Local gossip" : "Knows the way"), el("b", {}, witness.role)),
        costLabel(askHours(C, state, index))));
  }

  function flightRow(flight) {
    const tried = wasTried(C, state, flight.to);
    const hours = oneWayHours(C, state, flight);
    const line = tipHere(C, state)?.line;
    return el("li", {},
      el("button", { ...costPreview(hours), disabled: tried, onclick: () => onFly(flight) },
        el("b", {}, flight.name, flight.hint && el("small", {}, flight.hint)), // older cases have a hint or nothing
        tried ? el("span", { class: "cost" }, "Ruled out") : costLabel(hours)),
      flight.facts && el("ul", { class: "guide", "aria-label": "About " + flight.name }, flight.facts.map((fact, n) => el("li", { class: n === line && "pointed" }, fact))));
  }

  const hasFacts = () => C.cities[state.city].flights.some((flight) => flight.facts); // the oldest cases have none to compare
  function howToGo() {
    return (hasFacts() ? "Match the clues to the facts, then tap a " + placeWord() + ". " : "Tap the " + placeWord() + " that fits the clues. ") +
      (C.words?.oneWay || "Times are one way. A wrong turn costs the flight back too.");
  }

  /** One call to Flynn in each chase, for a player who has a clue and does not see what it means. */
  function bureau() {
    const tip = tipHere(C, state);
    if (tip) {
      return el("div", { class: "bureau", id: "bureau", tabindex: "-1" },
        picture("flynn-phone", ""),
        el("div", {}, el("h3", {}, "Flynn, on the phone"), el("p", {}, "\u201c" + PICKED_UP + "\u201d"), el("p", {}, tipText(tip))));
    }
    return helpable(C, state) >= 0 && el("button", { class: "call", ...costPreview(CALL), onclick: onPhone },
      el("span", {}, el("b", {}, "Stuck? Phone the bureau"), el("small", {}, "Flynn points at one fact. One call per chase.")),
      costLabel(CALL));
  }

  // "At least", because an easy leg can have two routes that do not fit.
  const inText = (role) => /\p{Lu}/u.test(role.slice(1)) ? role : role.toLowerCase();
  const tipText = ({ role, line }) => "Start with the " + inText(role) + ". Compare only the " + ["first", "second", "third"][line] + " fact of each " + placeWord() + ". At least one does not fit.";

  const PICKED_UP = "Flynn here. One fact is all you need.";
  function onPhone() {
    state = phone(C, state);
    if (state.status === "timeout") return endScreen();
    const scroll = window.scrollY;
    cityScreen(); // without the open note, which would dim the answer
    window.scrollTo(0, scroll);
    globalThis.Score?.say("flynn-call");
    const answer = document.getElementById("bureau");
    answer.focus({ preventScroll: true });
    watchRoutes(); // the page has moved
    uncover(answer);
    setTimeout(() => { live.textContent = "Flynn says: " + PICKED_UP + " " + tipText(tipHere(C, state)) + " It is " + clockText(C, state.hours) + ". " + buyerText(); }, 100);
  }

  /** From the clue to the routes, by the button at the bottom of a phone or by nod's note. */
  function toRoutes() {
    const heading = document.getElementById("next");
    heading.focus({ preventScroll: true });
    heading.closest(".board").scrollIntoView();
  }

  /** Flynn's note for this moment, if there is one. `index` is the witness who has just answered. */
  function noteNow(index) {
    if (canArrest(C, state)) return null;
    const { witnesses } = C.cities[state.city];
    const fresh = !witnesses.some((_, n) => wasAsked(C, state, n)); // nobody has been asked at this stop
    // The clock is explained after the suspects, or on arrival at the second stop for whoever did not look at them.
    const kind = index === undefined ? fresh && (state.city === 0 ? "ask" : "clock") : witnesses[index].kind === "person" ? "files" : "go";
    return kind && !notesShown().includes(kind) ? kind : null;
  }

  /** The card of a note. `close` takes it away, and `next` is what its button does. */
  function noteCard(kind, number, close, next = close, { text, button, total } = {}) {
    const { art } = NOTES[kind];
    text ??= NOTES[kind].text;
    button ??= NOTES[kind].button;
    total ??= Object.keys(NOTES).length;
    const then = (run) => () => { globalThis.Score?.hush(); run(); };
    return el("section", { class: "nod-note", "aria-label": "Flynn shows you around" },
      picture(art, ""),
      el("div", {},
        el("small", {}, "Flynn, " + number + " of " + total),
        el("p", {}, text()),
        el("div", { class: "ways" },
          el("button", { class: "primary", type: "button", onclick: then(next) }, button()),
          number < total && el("button", { class: "skip", type: "button", onclick: then(() => { keepNotes(...Object.keys(NOTES)); close(); }) }, "Skip the tour"))));
  }

  /** Puts a note on the page and lights what it is about. Returns what takes both away. */
  function placeNote(note, lit) {
    const desk = app.querySelector(".desk"), root = document.documentElement;
    lit.classList.add("lit");
    app.querySelector(".witnesses").after(note);
    // So that the end of the page can be scrolled out from behind it, and the Tab key never leads behind it.
    desk.style.paddingBottom = root.style.scrollPaddingBottom = note.offsetHeight + 40 + "px";
    return () => {
      note.remove();
      lit.classList.remove("lit");
      desk.style.paddingBottom = root.style.scrollPaddingBottom = "";
    };
  }

  let openNote; // the one on the screen, drawn again after a look at the suspects
  function nodNote({ kind, index, number = notesShown().length + 1 }) {
    keepNotes(kind);
    const lit = kind === "clock" ? app.querySelector(".clock") : index === undefined ? app.querySelector(".witnesses").parentElement : document.getElementById("witness-" + index);
    const close = () => {
      openNote.clear();
      openNote = null;
      watchRoutes();
      (index === undefined ? app.querySelector(".witness button") : lit).focus({ preventScroll: true });
    };
    const next = { go: () => { close(); toRoutes(); }, files: () => { close(); openFiles("open-files"); } }[kind];
    openNote = { kind, index, number, clear: placeNote(noteCard(kind, number, close, next), lit) };
    return NOTES[kind].text();
  }

  /** "Help" shows the notes again, one after the other, at any stop and to everybody. At the last stop there is no route to choose. */
  const helpNotes = () => Object.keys(NOTES).filter((kind) => kind !== "go" || !canArrest(C, state));
  function helpNote(at, moved = true) {
    const kinds = helpNotes(), kind = kinds[at], last = at === kinds.length - 1;
    openNote?.clear();
    keepNotes(...Object.keys(NOTES)); // or one of them would come again by itself
    const lit = { ask: ".ask-around", go: ".board", clock: ".clock" }[kind] || ".warrant";
    const text = AGAIN[kind] || NOTES[kind].text;
    const close = () => { openNote.clear(); openNote = null; watchRoutes(); help.focus({ preventScroll: true }); };
    const note = noteCard(kind, at + 1, close, last ? close : () => helpNote(at + 1), { text, button: () => last ? "Got it" : "Next", total: kinds.length });
    openNote = { help: at, clear: placeNote(note, app.querySelector(lit)) };
    watchRoutes();
    if (!moved) return;
    if (kind !== "clock") app.querySelector(lit).scrollIntoView();
    note.querySelector(".primary").focus({ preventScroll: true });
    setTimeout(() => { live.textContent = "Flynn says: " + text(); }, 100);
  }

  // On a phone the routes are below the clues, so a button leads there until they are in view.
  let watching;
  function watchRoutes() {
    watching?.disconnect();
    const bar = app.querySelector(".onward");
    if (!bar) return;
    const routes = app.querySelector(".board");
    const check = () => { bar.hidden = !!app.querySelector(".nod-note") || routes.getBoundingClientRect().top < innerHeight - 160; };
    check();
    watching = new IntersectionObserver(check, { rootMargin: "0px 0px -160px 0px" });
    watching.observe(routes);
  }

  /** Scrolls just far enough that nod's note or the button at the bottom of a phone does not cover this. */
  function uncover(node) {
    const cover = app.querySelector(".nod-note, .onward:not([hidden])");
    if (!cover || !window.matchMedia("(max-width: 860px)").matches) return;
    const { top, bottom } = node.getBoundingClientRect();
    window.scrollBy(0, Math.max(0, Math.min(bottom + 14 - cover.getBoundingClientRect().top, top - 110))); // 110 for the clock
  }

  function cityScreen(asked, again) {
    keepChase();
    const city = C.cities[state.city];
    const chosen = suspect(state.warrant);
    const last = canArrest(C, state);
    const clues = last ? [] : city.witnesses.filter((one, index) => one.kind !== "person" && wasAsked(C, state, index));
    // Fetched early, so the next pictures are there in time. A lazy picture outside the page would never load.
    if (!last) for (const one of [picture("city-" + C.cities[state.city + 1].id, ""), !calm() && view(state)].filter(Boolean)) one.firstChild.loading = "eager";
    show("city",
      timeBar(),
      el("nav", { class: "trail-strip", "aria-label": "Trail so far" },
        el("p", {}, "Stop " + (state.city + 1) + " of " + C.cities.length), trailList()),
      el("main", { class: "desk" },
        el("section", { class: "poster" },
          picture("city-" + city.id, city.name + ", " + city.country),
          el("h1", {}, city.name, " ", el("small", {}, city.country)),
          el("p", {}, city.arrival)),
        el("div", { class: "actions" },
          vesperNote(),
          el("section", { class: "ask-around" },
            el("h2", {}, "Witnesses"),
            state.city === 0 && el("p", { class: "steer" }, clues.length ? "Got a clue? Compare it with the " + placesWord() + " below." : "Start with someone who knows the way."),
            el("ul", { class: "witnesses" }, city.witnesses.map(witnessCard))),
          last
            ? el("section", { class: "board" },
              el("h2", {}, "The thief is in town"),
              el("p", {}, chosen
                ? "Your warrant names " + chosen.name + ". You get one chance."
                : "You need a name on the warrant first."),
              el("button", { class: "primary", id: "arrest", onclick: onArrest },
                chosen ? "Arrest " + chosen.name : "Make the arrest"))
            : el("section", { class: "board" },
              el("h2", { id: "next", tabindex: "-1" }, "Where did the thief go next?"),
              el("p", {}, howToGo()),
              clues.length > 0 && el("div", { class: "recap" }, // only on a phone: elsewhere the witnesses are in view
                el("h3", {}, "Your clues"),
                clues.map((one) => el("p", {}, one.says))),
              bureau(),
              el("ul", {}, board(C, state).map(flightRow)))),
        el("section", { class: "notebook" },
          el("div", { class: "warrant" },
            el("p", {}, "Warrant: ", el("b", {}, chosen ? chosen.name : "no name yet")),
            el("button", { id: "open-files", onclick: () => openFiles("open-files") },
              chosen ? "Change suspect" : "Suspect files")),
          // Bad advice with a twist: a liar is found by asking all of them, and a late answer comes at the last stop.
          !last && !isLate(C, state) && !["liar", "late"].includes(C.twist) && heard(C, state).length > 0 &&
            el("p", { class: "tip" }, "Sure already? Skip those who saw the thief and save the hours."),
          el("h2", {}, "Notebook"),
          noteList()),
        el("button", { class: "give-up", id: "give-up", onclick: askGiveUp }, "Give up the chase")),
      clues.length > 0 && el("div", { class: "onward" }, el("button", { class: "primary", onclick: toRoutes }, "Choose the next " + placeWord() + " \u2193")));
    const kind = noteNow(asked);
    openNote = null;
    if (again?.help >= 0) helpNote(again.help, false); // it stays after a look at the suspects
    const hint = again ? again.kind && nodNote(again) : kind && nodNote({ kind, index: asked });
    if (hint && !again?.number) sayNote(again?.kind || kind);
    watchRoutes();
    if (kind === "ask") uncover(app.querySelector(".witnesses"));
    if (hint && asked === undefined && !again?.number) { // not again for one that was open before
      setTimeout(() => { live.textContent = "Flynn says: " + hint; }, 100);
    }
    return hint;
  }

  function onAsk(index) {
    state = ask(C, state, index);
    const note = state.notes[state.notes.length - 1];
    if (state.status === "timeout") return endScreen(note);
    const scroll = window.scrollY;
    const hint = cityScreen(index);
    window.scrollTo(0, scroll);
    const answer = document.getElementById("witness-" + index);
    answer.focus({ preventScroll: true });
    watchRoutes(); // the page has moved
    uncover(answer);
    // Filled after the redraw so screen readers see a change.
    setTimeout(() => {
      live.textContent = "New clue. " + note.role + " says: " + note.says + " It is " +
        clockText(C, state.hours) + ". " + buyerText() + (hint ? " Flynn says: " + hint : "");
    }, 100);
  }

  function onFly(flight) {
    const before = state;
    travelScreen(flight, () => {
      state = fly(C, before, flight.to); // only now, so neither the clock nor the music tells how it went
      if (state.status === "timeout") endScreen();
      else if (state.city === before.city) wrongScreen(flight);
      else { count("stop" + (state.city + 1)); cityScreen(); sayVesper(); }
    });
  }

  function sayVesper() {
    const move = vesperNews();
    if (move?.voice) globalThis.Score?.say(move.voice);
    if (move) setTimeout(() => { live.textContent = [move.says && "A note from Vesper: " + move.says, move.won, move.effect].filter(Boolean).join(" "); }, 100);
  }

  // The same for a right and a wrong turn: it may not show where the player is going.
  const view = (s) => picture("travel-" + (unit(C) === 60 ? "air" : "road") + (isNight(C, s.hours) ? "-night" : "-day"), "", "view");

  const calm = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function travelScreen(flight, done) {
    if (calm()) return done();
    const before = state;
    const trip = Math.min(oneWayHours(C, before, flight), hoursLeft(C, before));
    const length = 2600;
    const clock = el("p", { class: "now", "aria-hidden": "true" }, clockText(C, before.hours));
    const start = performance.now();
    show("travel",
      el("main", { class: "travel" + (unit(C) === 60 ? "" : " local") },
        view(before),
        el("div", { class: "poster" },
          el("h1", {}, C.cities[before.city].name + " to " + flight.name),
          clock,
          el("button", { onclick: done }, "Skip"))));
    timer = setInterval(() => {
      const part = Math.min(1, (performance.now() - start) / length);
      clock.textContent = clockText(C, before.hours + Math.round(trip * part));
      if (part === 1) done();
    }, 60);
  }

  function wrongScreen(flight) {
    keepChase();
    const home = C.cities[state.city].name;
    show("wrong",
      timeBar(),
      el("main", { class: "poster single" },
        picture(C.words?.wrongPicture || "city-wrong", C.words?.wrongAlt || "A busy airport arrivals hall"),
        el("h1", {}, flight.name, " ", el("small", {}, "Wrong turn")),
        el("p", {}, flight.wrongLine),
        el("p", {}, "There and back cost you " + hoursText(flight.hours) + ". You are back in " + home + " on " +
          clockText(C, state.hours) + ". " + buyerText()),
        state.vesper && !isLate(C, state) && el("div", { class: "vesper" }, picture("flynn-frown", ""), el("p", {}, el("b", {}, "Flynn: "), "\u201cVesper will enjoy that one. Let us not make it a habit.\u201d")),
        el("button", { class: "primary", onclick: () => cityScreen() }, "Pick up the trail in " + home)));
  }

  function openFiles(returnTo, message) {
    const pick = (id) => { state = setWarrant(C, state, id); keepChase(); };
    const shown = notesShown();
    const note = !shown.includes("warrant") && noteCard("warrant", shown.length + 1, () => {
      note.remove();
      files.querySelector("input:checked, input").focus({ preventScroll: true });
    });
    if (note) keepNotes("warrant");
    files.setAttribute("aria-label", "Suspect files");
    files.replaceChildren(
      el("form", { method: "dialog" },
        el("div", { class: "files-head" },
          el("h2", {}, "Suspect files"),
          el("button", { class: "primary" }, "Done")),
        note,
        el("p", { class: !message && "pick-line" }, message || "Pick the name for your warrant. You can change it at any time."),
        TWISTS[C.twist] && el("p", {}, TWISTS[C.twist]),
        el("fieldset", {},
          el("legend", { class: "sr" }, "Name on the warrant"),
          // By name, so the order in the case file gives nothing away.
          [...C.suspects].sort((a, b) => a.name.localeCompare(b.name)).map((p) => el("label", { class: "suspect" },
            picture("thief-" + p.id, ""),
            el("span", { class: "pick" },
              el("input", { type: "radio", name: "warrant", value: p.id, checked: state.warrant === p.id,
                onchange: () => pick(p.id) }),
              el("b", {}, p.name)),
            el("span", { class: "traits" },
              ["hair", "hobby", "food", "accessory"].map((t) => el("span", {}, el("i", {}, t + " "), p[t]))),
            el("small", {}, p.blurb)))),
        el("h2", {}, "Your clues"),
        noteList()));
    files.onclose = () => {
      globalThis.Score?.hush();
      const scroll = window.scrollY;
      files.replaceChildren();
      const clock = !canArrest(C, state) && !notesShown().includes("clock") && { kind: "clock" };
      cityScreen(undefined, openNote || clock);
      window.scrollTo(0, scroll);
      document.getElementById(returnTo).focus({ preventScroll: true });
    };
    files.showModal();
    if (note) sayNote("warrant");
  }

  /** Ignores a tap in the first half second: it is the second half of a double click on what was there before. Keys work at once. */
  function settle(node) {
    const drawn = performance.now();
    node.addEventListener("click", (event) => {
      if (!event.detail || event.timeStamp - drawn >= 500) return; // when it was tapped, not when a busy browser gets to it
      event.preventDefault();
      event.stopImmediatePropagation();
    }, true);
    return node;
  }

  function askGiveUp() {
    files.setAttribute("aria-label", "Give up the chase?");
    files.replaceChildren(
      el("form", { method: "dialog", class: "question" },
        el("h2", {}, "Give up the chase?"),
        el("p", { id: "stakes" }, "The thief gets away. The postcards from the places you reached stay yours."),
        el("div", { class: "buttons" },
          el("button", { class: "primary", "aria-describedby": "stakes" }, "Keep chasing"),
          settle(el("button", { type: "button", onclick: () => {
            files.onclose = null;
            files.close();
            state = giveUp(state);
            endScreen();
            settle(app.querySelector("main")); // or a double tap leaves the ending, and the postcards are gone
          } }, "Give up the chase")))));
    files.onclose = () => document.getElementById("give-up").focus({ preventScroll: true }); // Safari does not do it after a click
    files.showModal();
  }

  function onArrest() {
    if (!state.warrant) return openFiles("arrest", "Choose a name for the warrant first, then make the arrest.");
    if (C.twist === "liar" && heard(C, state).length) return liarScreen();
    state = arrest(C, state);
    endScreen();
  }

  // Asked before the arrest is made, so nothing on this screen can tell how it went.
  function liarScreen() {
    const answer = (witness) => {
      count(!witness ? "unsure" : witness.lie ? "liar" : "honest");
      state = arrest(C, accuse(C, state, witness?.key));
      endScreen();
    };
    show("liar",
      el("main", { class: "poster single" },
        el("h1", {}, "Who lied to you?"),
        el("p", {}, "One witness lied about the thief. It may be someone you did not ask. Your answer does not change the arrest."),
        el("ul", { class: "witnesses" }, heard(C, state).map((w) =>
          el("li", { class: "witness" }, el("button", { onclick: () => answer(w) },
            el("span", {}, el("b", {}, w.role + ", " + w.city), el("q", {}, w.says)))))),
        el("button", { id: "no-liar", onclick: () => answer() }, "I can't tell")));
    settle(app.querySelector("main"));
  }

  const counted = new Set(); // in this chase
  const opened = new Set(); // cases, until the page is loaded again
  /** The owner's own browsers, which would change the numbers of a small game. story.js asks the server and notes it. */
  const hasBadge = () => {
    try { return localStorage.getItem("badge") === "on"; } catch { return false; } // storage blocked
  };
  /** Counts how a chase goes, each word once and on its own, and nothing about the player. The game never waits for it. */
  function count(what, seen = counted, key = what) {
    if (!online || seen.has(key) || hasBadge()) return;
    seen.add(key);
    fetch("api/play", {
      method: "POST", keepalive: true, headers: { "X-New-Case": "1", "Content-Type": "application/json" },
      body: JSON.stringify({ case: keyOf(C), what }),
    }).catch(() => {});
  }

  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue("--" + name);

  // For a case without a line of its own
  const QUIPS = [
    "I solved it sitting down. Standing seemed excessive.",
    "I needed one fact. I deduced the other ten.",
    "I never left my desk. The truth came to me.",
    "I noticed everything. Then I noticed the biscuits.",
    "I read the whole archive. It thanked me."
  ];
  const caseNumber = (one) => [...keyOf(one)].reduce((sum, letter) => sum + letter.codePointAt(0), 0); // the same on every visit
  const quip = (one) => one.quip || QUIPS[caseNumber(one) % QUIPS.length];
  const quipColours = (one) => [["mustard", "navy"], ["teal", "cream"], ["brick", "cream"], ["navy", "cream"]][caseNumber(one) % 4]; // the ground and the letters

  /** Loads a city's picture. Gives what draws the middle of it, as large as the frame needs. */
  async function cityPicture(city) {
    const img = picture("city-" + city.id, "").firstChild;
    img.loading = "eager"; // a lazy picture outside the page would never load
    await img.decode();
    return (pen, side, width, height) => {
      const scale = Math.max(width / img.naturalWidth, height / img.naturalHeight), w = width / scale, h = height / scale;
      pen.drawImage(img, (img.naturalWidth - w) / 2, (img.naturalHeight - h) / 2, w, h, side, side, width, height);
    };
  }

  /** Flynn's line in the largest letters that fit, on a colour that belongs to the case. */
  const quipPicture = (one) => (pen, side, width, height) => {
    const [ground, ink] = quipColours(one);
    pen.fillStyle = css(ground);
    pen.fillRect(side, side, width, height);
    pen.fillStyle = css(ink);
    const room = 72, words = ("\u201C" + quip(one).replaceAll("'", "\u2019") + "\u201D").split(" ");
    let size = 190, lines;
    do {
      size -= 6;
      pen.font = "700 " + size + "px " + css("poster");
      lines = [""];
      for (const word of words) {
        const longer = (lines.at(-1) + " " + word).trim();
        if (pen.measureText(longer).width > width - 2 * room && lines.at(-1)) lines.push(word); else lines[lines.length - 1] = longer;
      }
    } while (size > 40 && (lines.length * size * 1.14 > height - 2 * room || lines.some((line) => pen.measureText(line).width > width - 2 * room)));
    const top = side + (height - lines.length * size * 1.14) / 2 + size * 0.9;
    lines.forEach((line, i) => { pen.fillText(line, side + room, top + i * size * 1.14); });
  };

  /** Draws a travel postcard: a picture on cream paper with a name under it. Gives the file. */
  async function drawPostcard(canvas, name, title, loading) {
    const paint = await loading;
    // A canvas does not wait for a font. Without it the postcard gets the next one in the list.
    await Promise.all(["poster", "type"].map((face) => document.fonts.load("700 20px " + css(face), name + title))).catch(() => {});
    const pen = canvas.getContext("2d");
    const side = 36, width = canvas.width - 2 * side, height = 1000, foot = canvas.height - 50;
    const poster = "700 ?px " + css("poster"), type = "700 ?px " + css("type");
    const measure = (font) => (text) => { pen.font = font.replace("?", 100); return pen.measureText(text).width; };
    const write = (font, text, size, y, x = 0) => {
      pen.font = font.replace("?", size);
      pen.fillText(text, side + x, y);
    };
    pen.fillStyle = css("cream");
    pen.fillRect(0, 0, canvas.width, canvas.height);
    paint(pen, side, width, height);
    pen.strokeStyle = pen.fillStyle = css("navy");
    pen.lineWidth = 5; // an edge, because some skies have the colour of the paper
    pen.strokeRect(side + 2.5, side + 2.5, width - 5, height - 5);
    const { lines, size, spacing } = lettering(name.toUpperCase(), width, measure(poster));
    const capital = size * 0.76, below = size * spacing; // capitals are about three quarters of their size high
    let y = 1222 + (capital - below * (lines.length - 1)) / 2;
    for (const line of lines) { write(poster, line, size, y); y += below; }
    pen.fillStyle = css("teal");
    const site = "onthefly.cc", left = width - 0.32 * measure(poster)(site);
    write(type, title, Math.min(38, 100 * (left - 40) / measure(type)(title)), foot);
    write(poster, site, 32, foot, left);
    const blob = await new Promise((done) => { canvas.toBlob(done, "image/jpeg", 0.92); });
    return new File([blob], "on-the-fly-" + name.toLowerCase().split(/[^\p{L}\p{N}]+/u).filter(Boolean).join("-") + ".jpg", { type: blob.type });
  }

  // A postcard: its name, what it is, and what loads its picture
  const cityPostcard = (city) => [city.name, "the postcard from " + city.name, () => cityPicture(city)];
  const quipPostcard = (one) => ["Says Flynn", "the postcard with Flynn's line: " + quip(one), () => quipPicture(one)];

  /** A button with the postcard. It works once its file is ready: Safari opens the share menu only straight from a tap. */
  function postcardItem(one, [name, what, load], failed) {
    const canvas = el("canvas", { width: 1200, height: 1500 });
    const label = el("span", {}, "Download");
    const button = el("button", { type: "button", disabled: true }, canvas, label, el("span", { class: "sr" }, " " + what));
    drawPostcard(canvas, name, one.title, load()).then((file) => {
      // A laptop can have a share menu too, but often one that cannot save the file.
      // On an iPhone some apps lose the picture when a text comes with it (WebKit bug 251500). Only WebKit has `standalone`.
      const words = served && !("standalone" in navigator) && { text: "A postcard from " + one.title + ". Can you catch the thief?\n\n" + ABOUT, url: linkTo(keyOf(one)) };
      const data = { files: [file], ...words };
      const menu = matchMedia("(pointer: coarse)").matches && navigator.canShare?.(data) && data;
      if (menu) label.textContent = "Share";
      button.addEventListener("click", () => takeHome(file, menu));
      button.disabled = false;
    }).catch(failed); // no picture, or the browser does not let the page draw it
    return el("li", {}, button);
  }

  /** The postcards of an ending: the last stop reached, Flynn's, then the other stops. The page shows two until asked. */
  function postcardRow() {
    const [last, ...before] = reached(C, state).map(cityPostcard).reverse();
    const list = el("ul", { class: "postcards" },
      [last, quipPostcard(C), ...before].map((postcard) => {
        const item = postcardItem(C, postcard, () => {
          item.remove();
          if (!row.querySelector("li")) row.remove();
        });
        return item;
      }));
    const others = el("button", { onclick: () => {
      row.classList.remove("one");
      others.remove();
      heading.focus({ preventScroll: true }); // the button is gone, and Tab goes on with the first postcard
    } }, "Show the others");
    const heading = el("h2", { tabindex: "-1" }, "Your postcards");
    const row = el("section", { class: "shelf one" }, heading, list,
      el("p", {}, others, el("a", { href: addressOf("postcards") }, "All your postcards")));
    return row;
  }

  /** Shares the postcard with what `menu` holds, or saves it. */
  async function takeHome(file, menu) {
    if (menu && await shareMenu(menu)) return;
    const href = URL.createObjectURL(file);
    el("a", { href, download: file.name }).click();
    setTimeout(() => URL.revokeObjectURL(href), 60_000); // Safari reads it after the click
  }

  /** After a loss: what did not fit, or where the time went. Nothing the player has not earned. */
  function guide() {
    if (state.status === "won") return null;
    const parts = [];
    if (state.status === "wrongWarrant") {
      const { name } = suspect(state.warrant);
      const clues = against(C, state);
      const saw = C.cities.flatMap((city) => city.witnesses).filter((w) => w.kind === "person").length;
      const misfits = (some) => el("ul", { class: "misfits" }, some.map((w) => el("li", {},
        el("small", {}, w.role + ", " + w.city),
        el("blockquote", {}, w.says),
        el("p", {}, name.split(" ")[0] + "'s file says ", el("b", {}, w.file), "."))));
      parts.push(...clues.length
        ? [el("p", {}, "What you heard does not fit " + name + ":"), misfits(clues.slice(0, 1)), // one is enough to rule someone out
          clues.length > 1 && el("details", {}, el("summary", {}, clues.length === 2 ? "One more clue that does not fit" : clues.length - 1 + " more clues that do not fit"), misfits(clues.slice(1)))]
        : [el("p", {}, (heard(C, state).some((w) => w.lie) ? "Apart from the lie, nothing" : "Nothing") + " you heard rules out " + name + ". You asked " + heard(C, state).length + " of the " + saw +
          " witnesses who saw the thief. The others can tell you more.")]);
    }
    if (state.status === "timeout") {
      const { questions, call, wrong, right, cut } = timeSpent(C, state);
      parts.push(
        el("p", {}, "This is where your time went:"),
        el("ul", { class: "spent" }, [["Questions", questions], ["The call to the bureau", call], ["Wrong turns, there and back", wrong], ["The right way", right], ["The last trip, cut short", cut]]
          .filter(([, hours]) => hours).map(([what, hours]) => el("li", {}, what + " ", el("b", {}, hoursText(hours))))),
        el("p", {}, wrong
          ? "The right route fits both clues about the place. Hold each route's facts against both before you leave."
          : "You need not ask everyone. Once you know where to go, or who it was, skip the rest."));
    }
    return parts.length > 0 && el("section", { class: "guide" }, el("h2", {}, "Where the trail went cold"), parts);
  }

  /** After a loss: why the wrong routes of the solved legs were wrong. */
  function howCluesWorked() {
    const legs = state.status === "won" ? [] : solvedLegs(C, state);
    return legs.length > 0 && el("details", { class: "guide" }, el("summary", {}, "How the clues worked"),
      legs.map((leg) => [
        el("h3", {}, leg.from + " to " + leg.to),
        leg.clues.map((w) => el("blockquote", {}, w.says)),
        el("ul", { class: "reasons" }, leg.wrong.map((f) => el("li", {}, el("b", {}, f.name + ". "), f.wrongLine))),
      ]),
      legs.length < C.cities.length - 1 && el("p", {}, "The rest of the route stays a secret, so that you can play again."));
  }

  function endScreen(lastNote) {
    forgetChase();
    count(state.status);
    keepPlaces(C, reached(C, state).length);
    const [heading, text] = {
      won: ["Case closed", C.win],
      wrongWarrant: ["Wrong name on the warrant", C.wrongWarrant],
      timeout: ["Out of time", C.lose],
      gaveUp: ["The trail went cold", "You close the notebook and go home. The thief would like to thank you, but left no address."],
    }[state.status];
    const before = keptDaily();
    const daily = state.daily && dailyResult(C, state, state.daily, before);
    const counts = daily && daily !== before; // not a second try
    if (counts) keepDaily(daily);
    const person = ["won", "wrongWarrant"].includes(state.status) && suspect(state.warrant);
    const facts = earnedFacts(C, state);
    const firsts = C.cities.map((city) => city.learned[0]).filter((f) => facts.includes(f)).slice(0, 3); // one each from three stops
    const others = facts.filter((f) => !firsts.includes(f));
    const sourceOf = (url) => "Source: " + new URL(url).hostname.replace(/^www\./, "");
    // nod chose the source, and a page it read could have steered it. In a case that nobody has looked at, only Wikipedia is a link.
    const isSafe = (url) => C.order?.who !== "link" || /^https:\/\/([a-z-]+\.)?wikipedia\.org\//.test(url);
    const sourceLink = (url) => isSafe(url)
      ? el("a", { href: url, target: "_blank", rel: "noopener" }, sourceOf(url), el("span", { class: "sr" }, " (opens in a new tab)"))
      : el("span", {}, sourceOf(url));
    const factList = (some) => el("ul", { class: "facts" }, some.map((f) => el("li", {}, f.fact + " ", sourceLink(f.url))));
    const solved = state.status === "won";
    const late = isLate(C, state);
    if (solved) {
      keepRank(C, rank(C, state));
      count("rank" + rank(C, state));
      if (!late) count("buyer");
      if (!late && state.vesper) count("vesperCaught");
    }
    const familiar = solved && familiarCase(publicCases(), C, rankOf, person.id); // after a loss it could tell who did it
    const next = familiar || nextCase(publicCases(), C, rankOf);
    const again = el("button", { class: !solved && "cta", onclick: titleScreen }, "Play again");
    const onward = el("button", { class: solved && "cta", onclick: () => { go(next ? keyOf(next) : "mysteries"); } },
      next ? "Next case" : "All mysteries");
    const spare = meeting(C, state) - state.hours;
    const buyer = state.vesper ? "Vesper" : "The buyer";
    const beaten = state.vesper?.filter((move) => move.beaten).length;
    const liar = liarText(C, state.status);
    const lie = liar && C.cities.flatMap((city) => city.witnesses).find((w) => w.lie);
    show("end",
      el("main", { class: "page ending" },
        el("div", { class: "verdict" },
          person && el("button", { class: "arrested portrait", "aria-haspopup": "dialog", onclick: (event) => openPerson(event.currentTarget, person) },
            picture("thief-" + person.id, "Portrait of " + person.name), el("span", {}, "About " + person.name.split(" ")[0])),
          el("div", {},
            el("h1", {}, heading),
            el("p", {}, text),
            solved && el("p", {}, el("b", {}, late ? buyer + " got away. " : "You got both. "), late
              ? "You were " + hoursText(-spare) + " late for the meeting, but the thief was still there."
              : buyer + " walked in " + (spare ? hoursText(spare) + " later" : "right behind you") + ", and straight into your arms."),
            solved && state.vesper?.length > 0 && el("div", { class: "vesper" }, picture("vesper-" + (late ? "wave" : "laugh"), ""), el("p", {}, "Vesper made " + state.vesper.length + (state.vesper.length === 1 ? " move" : " moves") + ", and you beat " + (beaten || "none") + ". " + (late ? "\u201cNext time, do hurry.\u201d" : "\u201cOh, well played, detective.\u201d"))),
            solved && !state.vesper && !late && isMastered(C) && el("p", {}, "Too easy? \u201cPlay again\u201d also lets you play against Vesper, a new mode in beta."),
            solved && el("p", { class: "rank" }, el("b", {}, RANKS[rank(C, state)]), " ", rankHint(C, state)),
            counts && el("p", { class: "result" }, el("b", {}, "Daily mystery, " + dayText(daily.day)), marksRow(daily.marks), dailyWords({ ...daily, rank: 0 })), // the rank stands right above
            familiar && el("p", {}, person.name.split(" ")[0] + " is a suspect in the next case too."),
            el("div", { class: "buttons" },
              solved ? [onward, again] : [again, onward],
              served && el("button", { onclick: counts ? shareDaily(C, daily) : share }, "Share")))),
        C.order?.mood === "space" && el("p", { class: "signoff" }, "See you, space detective."),
        lastNote && el("p", {}, "The last thing you heard, from the " + lastNote.role + ": " + lastNote.says),
        guide(),
        el("div", { class: "rest" }, postcardRow(), el("div", { class: "folds" },
          solved && el("section", { class: "truth" }, el("h2", {}, "The true story"),
            // `like`: a case or a mystery that did not inspire this story. Nothing may say that it did.
            C.real && [el("h3", {}, C.real.like ? `A real ${C.real.like} like this one` : "The real case behind it"),
              C.real.title && el("p", { class: "name" }, C.real.title),
              el("p", {}, C.real.text), sourceLink(C.real.url)],
            el("p", {}, C.real ? (C.real.like ? "It did not inspire" : "It inspired") + " this story. The crime you solved is invented."
              : C.order?.theft ? "You asked for a real theft. We found none that we could confirm, so this crime is invented."
              : "The crime you solved is invented, and no real theft stands behind it."),
            el("h3", {}, "What was true in this chase"),
            factList(firsts),
            others.length > 0 && el("details", {}, el("summary", {}, others.length === 1 ? "Show one more fact" : `Show ${others.length} more facts`), factList(others))),
          solved && C.diary && el("details", { class: "diary" }, el("summary", {}, "The thief's diary"),
            C.diary.map((entry, n) => [el("h2", {}, C.cities[n].name), el("p", {}, entry)])),
          liar && el("details", { class: "lie" }, el("summary", {}, liarVerdict(C, state)),
            el("blockquote", {}, el("span", { class: "sr" }, "The lie: "), el("s", {}, lie.says)),
            el("p", {}, liar)),
          howCluesWorked(),
          el("details", {}, el("summary", {}, "How the case was built"),
            el("h2", {}, "Your route"),
            trailList(),
            el("p", { class: "deadline" }, "It is " + clockText(C, state.hours) + "." + (state.status === "timeout" ? " No time left." : "")),
            C.note && [el("h2", {}, "A note from nod"), el("blockquote", {}, el("p", {}, C.note))],
            !solved && [el("h2", {}, "What the clues were built on"),
              facts.length ? factList(facts) : el("p", {}, "Solve a leg of the chase to unlock the facts behind its clues.")],
            C.invented && el("p", {}, "The places in deep space are made up, so no page confirms them. Please do not book."),
            C.space && el("p", {}, "The places and the facts are real. Only the people who live there are made up. Please do not book.")),
          el("p", { class: "thanks" }, "Our new cases are written with nod, an AI agent by n8n. " + (C.invented ? "This one makes up two places in deep space. " : "") + "Thank you, nod. ", askNod({}, "Have nod write one for you"))))));
  }

  const look = document.documentElement.dataset;
  // Easier to read: a plain font and more space. The page sets it before anything is drawn.
  help.addEventListener("click", () => helpNote(0));

  const easy = document.getElementById("easy");
  const showEasy = () => easy.setAttribute("aria-pressed", String("easy" in look));
  easy.addEventListener("click", () => {
    if ("easy" in look) delete look.easy; else look.easy = "";
    try { localStorage.setItem("easy", "easy" in look ? "on" : "off"); } catch { /* not remembered */ }
    showEasy();
  });
  showEasy();

  // The settings panel listens already. The page to take music home does so as well, while it is open.
  if (globalThis.Score) {
    const panel = globalThis.Score.onchange;
    globalThis.Score.onchange = () => { panel?.(); redrawMusic?.(); };
  }

  const still = { __proto__: null, how: howScreen, privacy: privacyScreen, suspects: suspectsScreen, flynn: flynnScreen, vesper: vesperScreen, "why-nod": whyNodScreen, ...(served && { "take-home": takeHomeScreen, tour: tourScreen }), "whats-new": whatsNewScreen }; // pages that need no cases
  // The page is home, mysteries, one of those or a case. Old links have it after # or in ?case=.
  const oldPage = () => location.hash.slice(1) || new URLSearchParams(location.search).get("case") || "";
  const page = () => {
    const name = oldPage() || (served && location.pathname.split("/").pop()) || "home";
    return name === "posters" ? "postcards" : name; // what the postcards were called at first
  };
  const personAt = () => people.find((one) => one.id === page());
  function go(name) {
    if (!served) { location.hash = name; return; }
    if (name !== page()) history.pushState(null, "", addressOf(name));
    route();
  }
  function route() {
    if (served && /^[\w-]+$/.test(oldPage())) history.replaceState(null, "", addressOf(page()));
    if (files.open) { files.onclose = null; files.close(); }
    const found = CASES.find((one) => keyOf(one) === page());
    if (found) { C = found; setWaiting(keyOf(found), false); titleScreen(); count("opened", opened, keyOf(found)); } else if (page() === "mysteries") mysteriesScreen();
    else if (page() === "postcards") postcardsScreen();
    else if (page() === "daily") dailyScreen();
    else if (still[page()]) still[page()]();
    else if (personAt()) suspectScreen(personAt());
    else if (shelfAt()) shelfScreen(shelfAt());
    else if (page() !== "home" && (lost || served && !online)) lostScreen();
    else homeScreen();
  }
  /** Instead of the home page, which would look as if the link were wrong. */
  function lostScreen() {
    document.title = "The case did not open | On the Fly";
    show("lost", el("main", { class: "page gone" },
      el("h1", {}, "The case did not open"),
      el("p", {}, "Our server does not answer right now. Your link is fine, so please try again in a moment."),
      el("button", { class: "cta", onclick: () => location.reload() }, "Try again"),
      el("a", { href: addressOf("home") }, "Go to the home page")));
  }
  /** Until the cases are known, so that no page looks like an empty home page. */
  function waitScreen() {
    if (still[page()]) route();
    else if (page() === "home") homeScreen();
    else if (page() === "mysteries") {
      document.title = "All mysteries | On the Fly";
      show("mysteries", el("main", { class: "page wait" }, el("h1", {}, "All mysteries"), el("p", {}, "Loading the cases...")));
    } else if (page() === "postcards") {
      document.title = "The postcards | On the Fly";
      show("postcards", el("main", { class: "page wait" }, el("h1", {}, "The postcards"), el("p", {}, "Loading the cases...")));
    } else if (page() === "daily") {
      document.title = "The daily mystery | On the Fly";
      show("daily", el("main", { class: "page wait" }, el("h1", {}, "The daily mystery"), el("p", {}, "Loading the cases...")));
    } else if (personAt()) {
      document.title = personAt().name + " | On the Fly";
      show("suspects", el("main", { class: "page wait" }, el("h1", {}, personAt().name), el("p", {}, "One moment...")));
    } else if (shelfAt()) {
      document.title = shelfAt() + " | On the Fly";
      show("shelf", el("main", { class: "page wait" }, el("h1", {}, shelfAt()), el("p", {}, "Loading the cases...")));
    } else show("mysteries", el("main", { class: "page wait" }, el("h1", {}, "Opening the case"), el("p", {}, "One moment...")));
  }
  // Links work once the cases are known, so a late answer cannot interrupt a chase.
  const start = () => {
    started = true;
    addEventListener(served ? "popstate" : "hashchange", route);
    if (served) document.addEventListener("click", follow);
    if (!still[page()] || document.body.dataset.screen !== page()) route(); // someone may be reading it already
    else tell();
  };

  /** A plain click on a link to a page of the game changes the page without loading it, so the music plays on. */
  function follow(event) {
    const link = event.target.closest("a");
    if (!link || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const [, name] = link.origin === location.origin && !link.search && link.pathname.match(/^\/([\w-]*)$/) || [];
    if (name === undefined || !(["", "mysteries", "postcards", "daily", ...Object.keys(still), ...people.map((one) => one.id), ...SHELVES.map(([shelf]) => shelfPage(shelf))].includes(name) || CASES.some((one) => keyOf(one) === name))) return;
    event.preventDefault();
    go(name || "home");
  }

  const api = async (path) => {
    const early = path === "cases" && globalThis.early; // index.html has asked already
    if (early) globalThis.early = null; // an answer is read only once
    const response = await (early || fetch("api/" + path, { signal: AbortSignal.timeout(10_000) })); // one that hangs must not stop the rest
    if (!response.ok && response.status !== 404) throw new Error(path);
    return response.json();
  };
  /** For what a page cannot do without: asks again for a few seconds, because a new version of the game takes that long to start. */
  async function insist(path) {
    for (const wait of [1000, 2000, 4000]) {
      try { return await api(path); } catch (error) {
        if (["SyntaxError", "TimeoutError"].includes(error.name)) throw error; // an answer that makes no sense, or 10 seconds are gone already
      }
      await new Promise((done) => { setTimeout(done, wait); });
    }
    return api(path);
  }
  const isId = (id) => /^[0-9a-f-]{36}$/.test(id);
  const busy = (job) => ["queued", "running", "unknown"].includes(job.status);
  const add = (one) => { if (one.cities && !CASES.some((other) => keyOf(other) === keyOf(one))) CASES.push(one); };

  /** One case this browser ordered. Without an answer it stays as it was, and is asked about again. */
  async function askAbout(id) {
    const known = mine.find((job) => job.id === id);
    if (known && !busy(known)) return known;
    try {
      const job = await api("job/" + id);
      if (job.status === "done" && !CASES.some((one) => keyOf(one) === id)) add(await api("case/" + id));
      if (["queued", "running"].includes(job.status)) setWaiting(id, true);
      return job;
    } catch { return known || { id, status: "unknown" }; }
  }

  /** The cases this browser ordered, oldest first. "following" is the last one, which used to be left out of the list. */
  function orderedIds() {
    try {
      const ids = [...Object.values(JSON.parse(localStorage.getItem("ordered") || "{}")), localStorage.getItem("following")];
      return [...new Set(ids.filter(isId))];
    } catch { return []; } // storage blocked
  }

  let asking;
  function loadMine() {
    asking ||= Promise.all(orderedIds().map(askAbout)).then((jobs) => {
      mine = jobs.filter((job) => job.status).reverse();
      asking = null;
    });
    return asking;
  }

  const refresh = () => loadMine().then(() => { redraw?.(); tell(); });
  // Back from the story page: the browser may show this page as it was, without the new case.
  addEventListener("pageshow", (event) => { if (event.persisted) refresh(); });
  // Ordered in another tab. An answer still on its way does not know about it yet.
  addEventListener("storage", (event) => { if (event.key === "ordered") Promise.resolve(asking).then(refresh); });

  // Generated cases, only when the server is behind the page.
  if (served) {
    waitScreen();
    // The one in the address may be someone else's private case.
    Promise.all([insist("cases"), isId(page()) ? insist("case/" + page()).catch(() => { lost = true; return {}; }) : {}, loadMine()]).then(([made, linked]) => {
      [...made, linked].forEach(add);
    }).catch(() => { online = false; }).then(() => { // without the server, the two built-in cases still play
      start();
      if (asking) refresh(); // the list of cases failed first
      setInterval(() => { if (mine.some(busy)) refresh(); }, 5000);
    });
  } else start();
})();
