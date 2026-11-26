import pytest

from profiles.repository import ProfileRepository
from profiles.service import UserService


def make_service() -> tuple[UserService, ProfileRepository]:
    repository = ProfileRepository({
        1: {"name": "Ada Lovelace", "email": "ada@example.com", "city": "London"},
        2: {"name": "", "email": "alan@example.com", "city": "Manchester"},
    })
    return UserService(repository), repository


def test_get_profile_returns_the_stored_profile():
    service, _ = make_service()
    assert service.get_profile(1) == {"name": "Ada Lovelace", "email": "ada@example.com", "city": "London"}


def test_an_update_is_visible_right_away():
    service, _ = make_service()
    assert service.get_profile(1)["city"] == "London"
    service.update_profile(1, city="Paris")
    assert service.get_profile(1)["city"] == "Paris"


def test_only_some_fields_can_be_edited():
    service, _ = make_service()
    with pytest.raises(ValueError):
        service.update_profile(1, role="admin")


def test_display_name_falls_back_to_the_email():
    service, _ = make_service()
    assert service.display_name(2) == "alan@example.com"


def test_repeated_gets_read_the_repository_once():
    service, repository = make_service()
    service.get_profile(1)
    service.get_profile(1)
    assert repository.reads == 1
