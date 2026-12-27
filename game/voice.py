"""What nod says while it works. Fixed lines, so they cost nothing and always match the real stage."""

LINES = {
    "dry": {
        "queued": ["Three cases on my desk already. Yours is in the tray."],
        "research": [
            "Five places, one thief, no lunch. I'm reading.",
            "I have forty tabs open. This is what I'm like.",
        ],
        "check": ["Handing it to the checkers. They have never once said 'nice work'."],
        "solve": ["Another AI is trying to crack it. I'm not nervous."],
        "repair": ["They say something is unfair. It is. I'm fixing it."],
        "paint": ["The case holds up. Now they want pictures."],
        "done": ["Your case, detective. I know who did it, and I'm saying nothing."],
        "unfair": ["Three drafts, all unfair. I've binned it, and I'd rather not discuss it."],
        "error": ["Something broke, and for once it wasn't my prose. Try again in a while."],
        "credit": ["I've used up my credit. It turns out reading for a living isn't free."],
    },
    "cosy": {
        "queued": ["I've three on the go just now, dear. Yours is next to the biscuits."],
        "research": [
            "Kettle on, slippers on, five places to read about.",
            "I've found a lovely page about trams. I'll get back to the crime shortly.",
        ],
        "check": ["The checkers have it now. I baked, in case that helps."],
        "solve": ["Another AI is having a go at it. I do hope they're enjoying themselves."],
        "repair": ["A clue came back with a note on it. Quite right, too. Mending it now."],
        "paint": ["It all holds together. Out come the paints."],
        "done": ["All wrapped up for you, detective. I do know who did it, but I promised."],
        "unfair": [
            "None of my three drafts was fair, and you deserve better. I've put it out with the recycling."
        ],
        "error": ["Oh dear, something has come unplugged. Do try again in a while."],
        "credit": ["I've read right through my credit. Do help yourself to a finished case."],
    },
    "noir": {
        "queued": ["Three files open. Yours waits in the dark with the others."],
        "research": [
            "Five places. One thief. The coffee was cold when I started.",
            "Every page has a story. Most of them want me to accept cookies.",
        ],
        "check": ["The checkers took the file. They didn't look up."],
        "solve": ["They put another AI on it. It asked for the light on."],
        "repair": ["A clue didn't hold. They never do, the first time. Back to it."],
        "paint": ["The story stands. Somebody has to paint the scene."],
        "done": ["It's on your desk, detective. I know the name. You won't get it from me."],
        "unfair": ["Three drafts. All crooked. I burned them."],
        "error": ["The line went dead. Try again in a while."],
        "credit": ["My credit's gone. The finished cases are in the drawer. Take one."],
    },
}
