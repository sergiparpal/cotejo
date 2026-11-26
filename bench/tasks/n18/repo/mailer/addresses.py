"""Email addresses of the mailing lists' subscribers."""


def normalize_email(address: str) -> str:
    """Return the address in the form in which the lists store and compare it."""
    address = address.strip()
    if "@" not in address:
        raise ValueError(f"not an email address: {address!r}")
    return address.lower()


def domain_of(address: str) -> str:
    """Return the domain of an address, as the lists store it."""
    return normalize_email(address).rsplit("@", 1)[1]
