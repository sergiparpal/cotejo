"""Account operations."""

from audittrail.models import User
from audittrail.repository import Repository


def register_user(repo: Repository, username: str, email: str) -> User:
    """Create the account of a user who signs up on their own."""
    if "@" not in email:
        raise ValueError(f"not an email address: {email}")
    user = User(id=f"user:{username}", username=username, email=email)
    repo.save(user)
    return user
