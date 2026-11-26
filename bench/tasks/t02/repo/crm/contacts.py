"""The contacts of the address book."""

from dataclasses import dataclass

from crm.names import split_name


@dataclass(frozen=True)
class Contact:
    full_name: str
    email: str

    @property
    def first_name(self) -> str:
        return split_name(self.full_name)[0]

    @property
    def last_name(self) -> str:
        return split_name(self.full_name)[1]


def sort_contacts(contacts: list[Contact]) -> list[Contact]:
    """The contacts in address book order: by last name, then by first name."""
    return sorted(contacts, key=lambda contact: (contact.last_name.lower(), contact.first_name.lower()))


def greeting(contact: Contact) -> str:
    """The salutation of the emails sent to a contact."""
    return f"Dear {contact.first_name},"
