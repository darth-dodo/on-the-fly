# Everything runs on one Sprite, and nod reaches its AI through our bridge

nod needs a real computer: it is six Docker containers, one of them a web browser. With the game on the same Fly Sprite, the two can share a folder instead of needing storage or a message service. The key for the AI is added by Fly's connector and is never on the machine. Only the Sprite itself can reach the connector and nod lives in containers, so `scripts/nod_gateway.py` passes nod's calls on. It refuses nod's browser container, which opens untrusted pages and must not be able to spend money.

**Consequences:** if the Sprite is down, so is the game. The bridge is the one place that sees every AI call of nod, which is why costs are measured there.

Written on 28 December 2026 from [#1](https://github.com/darth-dodo/on-the-fly/issues/1), [#102](https://github.com/darth-dodo/on-the-fly/issues/102).
