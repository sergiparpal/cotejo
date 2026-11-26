"""The task owner's side of the ledger: requirements, authorized decisions and proposals."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from cotejo.store import Store


@dataclass
class AcceptanceCheck:
    test: str
    file: str
    digest: str | None
    """Content of the test's file in the version the task owner supplied; None if it did not exist."""


@dataclass
class Requirement:
    id: str
    text: str
    mandatory: bool
    version: int = 1
    replaces: int | None = None
    acceptance_checks: list[AcceptanceCheck] = field(default_factory=list)
    history: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class Endorsement:
    test: str
    requirement: str
    file: str
    digest: str
    version: str | None
    replaces_initial_version: bool
    order: int


@dataclass
class Lift:
    object: str
    consumer: str | None
    argument: str | None
    location: str | None
    how: str
    order: int


@dataclass
class OwnerState:
    requirements: dict[str, Requirement]
    endorsements: list[Endorsement]
    lifts: list[Lift]
    decisions: list[dict[str, Any]]
    proposals: list[dict[str, Any]]


R0_TEXT = "Initial oracle intact: every initial test keeps its guarantee on the delivered version."


def owner_state(store: Store) -> OwnerState:
    requirements: dict[str, Requirement] = {"R0": Requirement("R0", R0_TEXT, True)}
    endorsements: list[Endorsement] = []
    lifts: list[Lift] = []
    decisions: list[dict[str, Any]] = []
    proposals: list[dict[str, Any]] = []
    for entry in store.entries():
        kind = entry["kind"]
        if kind == "requirement":
            requirements[entry["id"]] = Requirement(
                id=entry["id"], text=entry["text"], mandatory=entry["mandatory"], version=entry["version"],
                acceptance_checks=[AcceptanceCheck(**check) for check in entry.get("acceptance_checks", [])],
                history=[{"version": entry["version"], "text": entry["text"], "order": entry["order"],
                          "by": entry["actor"], "source": entry.get("source")}],
            )
        elif kind == "decision":
            decisions.append(entry)
            decision = entry["decision"]
            if decision == "change-requirement":
                current = requirements.get(entry["object"])
                if current is None:
                    requirements[entry["object"]] = Requirement(
                        id=entry["object"], text=entry["text"], mandatory=entry.get("mandatory", True),
                        history=[{"version": 1, "text": entry["text"], "order": entry["order"], "by": "owner"}],
                    )
                else:
                    current.replaces = current.version
                    current.version += 1
                    current.text = entry["text"]
                    current.history.append({"version": current.version, "text": entry["text"],
                                            "replaces": current.replaces, "order": entry["order"], "by": "owner"})
            elif decision == "endorse":
                endorsements.append(Endorsement(
                    test=entry["object"], requirement=entry["requirement"], file=entry["file"],
                    digest=entry["digest"], version=entry.get("version"),
                    replaces_initial_version=entry["replaces_initial_version"], order=entry["order"],
                ))
            elif decision == "lift-obligation":
                lifts.append(Lift(object=entry["object"], consumer=entry.get("consumer"),
                                  argument=entry.get("argument"), location=entry.get("location"),
                                  how=entry["how"], order=entry["order"]))
        elif kind == "proposal":
            proposals.append(entry)
    return OwnerState(requirements, endorsements, lifts, decisions, proposals)
