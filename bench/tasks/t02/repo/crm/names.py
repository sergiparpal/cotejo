"""Names of the contacts, as the address book stores and shows them."""


def split_name(full: str) -> tuple[str, str]:
    """Split a full name into its first name and its last name."""
    words = full.split()
    if not words:
        return "", ""
    return words[0], " ".join(words[1:])


def display_name(full: str) -> str:
    """The name as the contact list shows it, last name first: "Lovelace, Ada"."""
    first, last = split_name(full)
    return f"{last}, {first}" if last else first


def initials(full: str) -> str:
    """The initials of every word of the name, such as "A.L." for "Ada Lovelace"."""
    return "".join(f"{word[0].upper()}." for word in full.split())
