"""Import of contacts from the CSV export of the old address book."""

import csv
import io
from collections.abc import Iterable

from audittrail.models import Contact
from audittrail.repository import Repository


def import_rows(repo: Repository, rows: Iterable[dict[str, str]]) -> int:
    """Save a contact for each row that has an email address, and return how many were saved."""
    saved = 0
    for row in rows:
        email = row.get("email", "").strip()
        if not email:
            continue
        repo.save(Contact(id=f"contact:{row['id'].strip()}", name=row["name"].strip(), email=email))
        saved += 1
    return saved


def import_csv(repo: Repository, text: str) -> int:
    """Import the contacts of a CSV export with the columns id, name and email."""
    return import_rows(repo, csv.DictReader(io.StringIO(text)))
