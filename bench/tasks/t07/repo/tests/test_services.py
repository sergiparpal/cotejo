import pytest

from audittrail.models import User
from audittrail.repository import Repository
from audittrail.services import register_user


def test_register_user_stores_the_account():
    repo = Repository()
    user = register_user(repo, "ada", "ada@example.com")
    assert user == User("user:ada", "ada", "ada@example.com")
    assert repo.get("user:ada") == user


def test_register_user_rejects_an_invalid_email():
    repo = Repository()
    with pytest.raises(ValueError):
        register_user(repo, "ada", "not-an-email")
    assert len(repo) == 0


def test_registration_is_audited_as_the_new_user():
    repo = Repository()
    register_user(repo, "ada", "ada@example.com")
    assert repo.audit == [("user:ada", "ada")]
