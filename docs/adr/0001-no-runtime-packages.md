# The game needs no packages to run

**Replaced by [0018](0018-fastapi-with-threads.md)** for the server. The page still needs no packages and no build step.

The server uses only Python's standard library and the page is plain JavaScript without a build step. So there are no packages to install or update on the Sprite. Making pictures does need one program there, ffmpeg.

**Consequences:** `package.json` and `pyproject.toml` hold tools for checking only. No issue compares this with a framework.

Written on 28 December 2026 from [#2](https://github.com/darth-dodo/on-the-fly/issues/2), [#23](https://github.com/darth-dodo/on-the-fly/issues/23).
