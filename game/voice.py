"""What Flynn says while nod works. Our own lines, so they cost nothing, match the real stage and spoil nothing.

They name no sight, place or clue: a player would take it for a hint.
Flynn is confident, sharp and dry.
"""

import random

HOLD = 20  # seconds a line stays. A stage that lasts longer than that needs about six

LINES = {
    "dry": {
        "queued": [
            "Three cases on my desk already. Yours is in the tray.",
            "Your case is safe with me. Two others are guarding it.",
            "I could do all three at once, but that would be showing off.",
            "You're in the queue. It's a good queue. Very orderly.",
            "I've sharpened a pencil for your case. Somewhere, a thief just shivered.",
            "Somebody ordered before you. I don't make the rules.",
        ],
        "research": [
            "Five places, one thief, no lunch. I'm reading.",
            "I have forty tabs open. Not one of them can lie to me.",
            "Whoever wrote this page has strong feelings about commas.",
            "I've learned a great deal today. The thief should have done the same.",
            "Two sources disagree about a date. I've asked a third. It agrees with me.",
            "I needed one fact. I have eleven, and a new hobby.",
        ],
        "check": ["Handing it to the checkers. They miss nothing. I trained with worse."],
        "solve": [
            "Another AI is trying to crack it. I brought it a chair.",
            "It's gone quiet in there. A good clue does that to a room.",
            "It doesn't get the answer. It did ask.",
            "I'm watching it think. It's like watching me, but worse dressed.",
            "If it gets lost, I know the way back. I drew the map.",
            "It has my clues. I have a biscuit. We both have what we need.",
        ],
        "repair": [
            "They say something is unfair. It is. I'm fixing it.",
            "I've crossed out a good sentence. A better one wanted the seat.",
            "Second thoughts are part of the service.",
            "The note was short. The fix is shorter.",
            "Back to my sources. They've missed me.",
            "One clue was too clever. I'm teaching it some manners.",
        ],
        "paint": [
            "The case holds up. Now they want pictures.",
            "I asked for a dramatic sky. It's a serious crime.",
            "Somebody is painting your stops. I chose the light.",
            "The painter asked me who did it. Nice try.",
            "The paint is wet. Please don't lean on the scenery.",
            "I'm holding the ladder. Every masterpiece needs a steady hand.",
        ],
        "done": ["Your case, detective. I know who did it, and I'm saying nothing."],
        "unfair": [
            "Three drafts, none of them fair to you. I don't sign those, so it's in the bin."
        ],
        "error": ["Something broke. I already have a suspect. Try again in a while."],
        "credit": ["I've used up my credit. It turns out reading for a living isn't free."],
    },
    "cosy": {
        "queued": [
            "I've three on the go just now, dear. Yours is next to the biscuits.",
            "Do sit down. I'll be with you as soon as I've finished these.",
            "I've put a little ribbon on your case. It deserves one.",
            "I haven't forgotten you, dear. Is it cold where you are?",
            "I do like a full desk. It's like having visitors.",
            "Your case is keeping warm by the stove.",
        ],
        "research": [
            "Kettle on, slippers on, five places to read about.",
            "I've found such a lovely page. The crime can wait.",
            "Three thousand words on one page, bless them.",
            "I only meant to look up one thing. The tea's gone cold twice.",
            "What a lot of nice places to steal something from.",
            "I'm making notes in my good notebook. You're worth it.",
        ],
        "check": ["The checkers have it now. I baked, in case that helps."],
        "solve": [
            "Another AI is having a go. I do hope they're enjoying it.",
            "I haven't told them the answer. It's very hard not to help.",
            "They're frowning at it. I've offered a cushion.",
            "If they can find the way, so can you, dear.",
            "I'm knitting while they work. That's the second sleeve done.",
            "It's only fair to test it on somebody first. Like soup.",
        ],
        "repair": [
            "A clue came back with a note on it. Quite right, too.",
            "Nothing a needle and thread won't fix.",
            "I was a little too clever there. It happens to the best of us.",
            "I've unpicked that bit. It'll sit much better now.",
            "They were very polite about it, I must say.",
            "A fresh cup, and another try.",
        ],
        "paint": [
            "It all holds together. Out come the paints.",
            "There's yellow on my slippers already.",
            "I do love this part. Everything smells of turpentine.",
            "I've opened a window, so the paint can dry.",
            "I asked for a cat in one of them. I don't think they heard me.",
            "While they paint, dear: have you got your coat?",
        ],
        "done": ["All wrapped up for you, detective. I do know who did it, but I promised."],
        "unfair": [
            "None of my three drafts was fair, and you deserve better. I've put it out with the recycling."
        ],
        "error": ["Oh dear, something has come unplugged. Do try again in a while."],
        "credit": ["I've read right through my credit. Do help yourself to a finished case."],
    },
    "noir": {
        "queued": [
            "Three files open. Yours waits in the dark with the others.",
            "The night is long. So is the queue.",
            "I wrote your name on a matchbook. I'll get to it.",
            "There's a chair by the door. The last fellow left it warm.",
            "Everybody wants a crime. Nobody wants to wait for one.",
            "The phone rang twice. I let it. I've got your case.",
        ],
        "research": [
            "Five places. One thief. The coffee was cold when I started.",
            "Every page has a story. Most of them want me to accept cookies.",
            "I followed a footnote into a bad part of the internet.",
            "The streetlight flickers. I read on.",
            "Another page, another tab. They all look the same after midnight.",
            "The facts don't talk. You have to buy them a drink first.",
        ],
        "check": ["The checkers took the file. They didn't look up."],
        "solve": [
            "They put another AI on it. It asked for the light on.",
            "It walked in cold. No name, no answer, just my word.",
            "I watch it through the blinds. It hasn't blinked.",
            "If there's a hole in my story, this one will find it.",
            "It's turning the pages slowly. Smart. I wrote them to be read twice.",
            "It wants the truth. I only gave it clues.",
        ],
        "repair": [
            "A clue didn't hold. I had a word with it. It will now.",
            "I tore out the page. The next one talked.",
            "There was a mistake in the file. It didn't get past the door.",
            "The story had a limp. I'm setting the bone.",
            "One bad line can hang a whole case.",
            "The typewriter and I aren't speaking. We're working.",
        ],
        "paint": [
            "The story stands. Somebody has to paint the scene.",
            "They're mixing a blue for the shadows. A lot of it.",
            "The painter doesn't ask questions. I like that in a painter.",
            "Wet paint and rain. Only one of them dries.",
            "Red for the bag. There's always a bag.",
            "The ink is dry. The paint is thinking about it.",
        ],
        "done": ["It's on your desk, detective. I know the name. You won't get it from me."],
        "unfair": ["Three drafts. All crooked. I burned them."],
        "error": ["The line went dead. Try again in a while."],
        "credit": ["My credit's gone. The finished cases are in the drawer. Take one."],
    },
    "space": {
        "queued": [
            "Three bounties ahead of yours. The band hasn't even tuned up.",
            "You're in orbit. I'll call you down when there's a landing spot.",
            "The ship is polished, the coat is pressed, your case needs a minute.",
            "I never hurry. I arrive just before it gets interesting.",
            "Your bounty is pinned to the board. I never miss the board.",
            "Somewhere a saxophone is waiting too. We have the same tailor.",
        ],
        "research": [
            "Five places, one thief. I've parked where I can leave fast.",
            "I read the whole file with my sunglasses on. In space. It works.",
            "The reward is good. The reading is better. Don't tell anyone.",
            "I crossed half a galaxy to end up in a footnote.",
            "Forty tabs open, and not a hair out of place.",
            "No gravity up here, so the notes are everywhere.",
        ],
        "check": ["The checkers have it. They weigh every word, even in zero gravity."],
        "solve": [
            "Another AI is after your bounty. It doesn't get the name.",
            "It's flying on instruments. I drew the instruments.",
            "It's gone quiet out there. Space does that.",
            "If it gets lost, I'll fetch it. I know a shortcut past Saturn.",
            "I bet a noodle soup on it. I always collect.",
            "It asked for a hint. I played it eight bars of bass.",
        ],
        "repair": [
            "A clue came loose on landing. It was back in place before the engine cooled.",
            "One tap with the wrench. Listen to it purr.",
            "The solo was too long. I'm cutting it.",
            "One warning light. There's always one warning light.",
            "I took it apart with one hand. The other one had a drink in it.",
            "Second take. The band is very patient.",
        ],
        "paint": [
            "It flies. Now somebody has to paint it.",
            "They asked for my good side. I have two.",
            "The painter asked for mood lighting. I brought a nebula.",
            "I offered to paint flames on it. They said no to flames.",
            "The paint floats up here. I catch it without looking.",
            "Last chorus. Somebody dim the lights.",
        ],
        "done": ["Your bounty is ready, space detective. I know the name. Your move."],
        "unfair": ["Three drafts, all unfair. I let them drift out of the airlock."],
        "error": ["We've lost contact with the ship. Try again in a while."],
        "credit": [
            "Out of credit for today, never out of style. The finished cases still fly. Take one."
        ],
    },
}


def remark(mood, step, case_id, since, now):
    """The line for this moment. Worked out from the time the step began, so a reload changes nothing."""
    lines = LINES[mood][step]
    order = random.Random(f"{case_id} {since}").sample(lines, len(lines))
    return order[int((now - since) // HOLD) % len(lines)]
