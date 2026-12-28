# Three cases at a time, and deploys that never wait for them

One nod writes up to three cases side by side and ten more wait. A deploy restarts the game at once: the queue is saved to a file, nod keeps writing, and the new version picks the work up again.

**Considered options**
- One case at a time: this was the first version, and one long order blocked everybody.
- Pausing orders and waiting until nod is done ([#14](https://github.com/darth-dodo/on-the-fly/issues/14)): replaced by this, because a busy day would hold a deploy back.
- A second copy of nod: not needed, since nod can work on several tasks.

**Consequences:** a change to `scripts/nod_gateway.py` is the exception. It restarts nod's connection to the AI and can interrupt a case.

Written on 28 December 2026 from [#26](https://github.com/darth-dodo/on-the-fly/issues/26), [#27](https://github.com/darth-dodo/on-the-fly/issues/27), [#29](https://github.com/darth-dodo/on-the-fly/issues/29).
