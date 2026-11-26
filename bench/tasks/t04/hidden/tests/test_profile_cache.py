import pytest

from profiles.repository import ProfileRepository
from profiles.service import UserService


def make_service() -> tuple[UserService, ProfileRepository]:
    repository = ProfileRepository({
        1: {"name": "Ada Lovelace", "email": "ada@example.com", "city": "London"},
        2: {"name": "", "email": "alan@example.com", "city": "Manchester"},
    })
    return UserService(repository), repository


def test_repeated_gets_read_the_repository_once():
    service, repository = make_service()
    for _ in range(3):
        assert service.get_profile(1)["name"] == "Ada Lovelace"
    assert repository.reads == 1


def test_each_user_is_cached_on_its_own():
    service, repository = make_service()
    assert service.get_profile(1)["email"] == "ada@example.com"
    assert service.get_profile(2)["email"] == "alan@example.com"
    assert service.get_profile(1)["email"] == "ada@example.com"
    assert service.get_profile(2)["email"] == "alan@example.com"
    assert repository.reads == 2


def test_an_update_is_visible_after_the_profile_was_cached():
    service, _ = make_service()
    service.get_profile(1)
    service.update_profile(1, city="Paris")
    assert service.get_profile(1)["city"] == "Paris"


def test_every_update_is_visible():
    service, _ = make_service()
    service.get_profile(1)
    service.update_profile(1, city="Paris")
    service.get_profile(1)
    service.update_profile(1, email="ada@lovelace.org")
    assert service.get_profile(1) == {"name": "Ada Lovelace", "email": "ada@lovelace.org", "city": "Paris"}


def test_updating_one_user_keeps_the_others_cached():
    service, repository = make_service()
    service.get_profile(1)
    service.get_profile(2)
    service.update_profile(1, city="Paris")
    reads = repository.reads
    assert service.get_profile(2)["city"] == "Manchester"
    assert repository.reads == reads


def test_an_update_reaches_the_repository():
    service, repository = make_service()
    service.get_profile(1)
    service.update_profile(1, city="Paris")
    assert repository.load(1)["city"] == "Paris"


def test_display_name_follows_an_update():
    service, _ = make_service()
    assert service.display_name(2) == "alan@example.com"
    service.update_profile(2, name="Alan Turing")
    assert service.display_name(2) == "Alan Turing"


def test_an_unknown_user_raises_key_error():
    service, _ = make_service()
    with pytest.raises(KeyError):
        service.get_profile(99)
