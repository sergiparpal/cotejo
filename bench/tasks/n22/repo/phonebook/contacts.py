"""The contacts of the phone book and the search behind its search box."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Contact:
    first: str
    last: str
    phone: str

    @property
    def name(self) -> str:
        return f"{self.first} {self.last}"


def parse_contact(line: str) -> Contact:
    """Read a contact from a line such as "Ana;Bosch;+34 600 111 222"."""
    first, last, phone = (field.strip() for field in line.split(";"))
    return Contact(first, last, phone)


def load_contacts(text: str) -> list[Contact]:
    """Read one contact per line, skipping blank lines and comments that start with "#"."""
    return [parse_contact(line) for line in text.splitlines()
            if line.strip() and not line.lstrip().startswith("#")]


def search(contacts: list[Contact], query: str) -> list[Contact]:
    """The contacts whose name starts with query, in the order the search box lists them."""
    found = [contact for contact in contacts if contact.first.startswith(query)]
    return sorted(found, key=lambda contact: contact.first)
