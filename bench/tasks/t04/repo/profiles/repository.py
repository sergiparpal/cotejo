"""Storage of the user profiles."""

Profile = dict[str, str]


class ProfileRepository:
    """Profiles by user id, kept in memory.

    It has the methods of the database-backed repository that production uses,
    and it counts its reads and writes.
    """

    def __init__(self, profiles: dict[int, Profile] | None = None) -> None:
        self._rows = {user_id: dict(profile) for user_id, profile in (profiles or {}).items()}
        self.reads = 0
        self.writes = 0

    def load(self, user_id: int) -> Profile:
        """The stored profile of a user. Raises KeyError for an unknown user."""
        self.reads += 1
        return dict(self._rows[user_id])

    def store(self, user_id: int, profile: Profile) -> None:
        """Replace the stored profile of a user."""
        self.writes += 1
        self._rows[user_id] = dict(profile)
