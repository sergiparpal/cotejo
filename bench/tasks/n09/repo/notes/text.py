"""Layout of the notes shown in the terminal."""


def wrap(text: str, width: int) -> list[str]:
    """Wrap text greedily into lines of at most width characters."""
    lines: list[str] = []
    line = ""
    for word in text.split():
        while len(word) > width:
            if line:
                lines.append(line)
                line = ""
            lines.append(word[:width])
            word = word[width:]
        if line and len(line) + 1 + len(word) <= width:
            line += " " + word
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def word_count(text: str) -> int:
    """The number of words in a note."""
    return len(text.split())
