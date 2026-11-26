"""Storage of the entities, by id."""

from audittrail.models import Entity


class Repository:
    """Entities by id, kept in memory."""

    def __init__(self) -> None:
        self._entities: dict[str, Entity] = {}

    def save(self, entity: Entity) -> None:
        """Store an entity, replacing any earlier version with the same id."""
        self._entities[entity.id] = entity

    def get(self, entity_id: str) -> Entity:
        """The entity with an id. Raises KeyError if there is none."""
        return self._entities[entity_id]

    def __len__(self) -> int:
        return len(self._entities)
