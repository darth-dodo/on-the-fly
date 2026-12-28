# Cases and the queue are files, with two small databases beside them

Each case is a JSON file and the queue is one file. SQLite holds only which cases are hidden (`cases.db`) and how attempts and plays went (`attempts.db`). There is one server, and with a store elsewhere every page would wait for the network.

**Considered options**
- Redis or another store outside the machine: rejected for the reason above.
- One database for both: rejected, because moving the hidden list could have brought a hidden case back.

**Consequences:** the server must never create `cases.db`. A deploy tries the new version in a folder that is then copied over the live one, so an empty database made there would replace the real one. There is no backup of cases that players ordered. That was left out of [#48](https://github.com/darth-dodo/on-the-fly/issues/48) without a recorded reason, and is listed as a weak point in `docs/ARCHITECTURE.md`.

Written on 28 December 2026 from [#36](https://github.com/darth-dodo/on-the-fly/issues/36), [#48](https://github.com/darth-dodo/on-the-fly/issues/48), [#51](https://github.com/darth-dodo/on-the-fly/issues/51).
