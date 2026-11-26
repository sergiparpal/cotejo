"""The profile operations that the account pages use."""

from profiles.repository import Profile, ProfileRepository

EDITABLE_FIELDS = frozenset({"name", "email", "city"})


class UserService:
    def __init__(self, repository: ProfileRepository) -> None:
        self.repository = repository

    def get_profile(self, user_id: int) -> Profile:
        """The profile of a user. Raises KeyError for an unknown user."""
        return self.repository.load(user_id)

    def update_profile(self, user_id: int, **changes: str) -> Profile:
        """Change some fields of a user's profile and return the updated profile."""
        unknown = sorted(set(changes) - EDITABLE_FIELDS)
        if unknown:
            raise ValueError(f"these fields cannot be edited: {', '.join(unknown)}")
        profile = {**self.repository.load(user_id), **changes}
        self.repository.store(user_id, profile)
        return profile

    def display_name(self, user_id: int) -> str:
        """The name to show for a user: their name, or their email if they gave none."""
        profile = self.get_profile(user_id)
        return profile["name"] or profile["email"]
