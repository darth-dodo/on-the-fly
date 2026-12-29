"""Files that are never seen half written."""


def save(path, text):
    """In one step, so nobody ever reads half a file."""
    part = path.with_suffix(".part")
    part.write_text(text, encoding="utf-8")
    part.replace(path)
