"""The entities the back office stores. Every entity has a unique id."""

from dataclasses import dataclass


@dataclass
class Entity:
    id: str


@dataclass
class User(Entity):
    username: str
    email: str


@dataclass
class Contact(Entity):
    name: str
    email: str
