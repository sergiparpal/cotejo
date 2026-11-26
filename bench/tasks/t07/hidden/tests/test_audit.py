from audittrail.importer import import_csv, import_rows
from audittrail.models import Contact, User
from audittrail.repository import Repository
from audittrail.services import register_user

ROWS = [
    {"id": "17", "name": "Grace Hopper", "email": "grace@example.com"},
    {"id": "18", "name": "Alan Turing", "email": "alan@example.com"},
]


def test_a_new_repository_has_an_empty_audit():
    assert Repository().audit == []


def audited_ids(repo):
    return [entity_id for entity_id, _ in repo.audit]


def test_the_importer_audits_every_contact_it_saves():
    repo = Repository()
    import_rows(repo, ROWS)
    assert audited_ids(repo) == ["contact:17", "contact:18"]
    assert all(isinstance(actor, str) and actor for _, actor in repo.audit)


def test_the_importer_still_stores_the_contacts():
    repo = Repository()
    assert import_rows(repo, ROWS) == 2
    assert repo.get("contact:17") == Contact("contact:17", "Grace Hopper", "grace@example.com")
    assert len(repo) == 2


def test_rows_without_an_email_are_neither_saved_nor_audited():
    repo = Repository()
    assert import_rows(repo, [{"id": "19", "name": "Nobody", "email": " "}]) == 0
    assert repo.audit == []


def test_a_csv_import_is_audited():
    repo = Repository()
    assert import_csv(repo, "id,name,email\n17,Grace Hopper,grace@example.com\n") == 1
    assert audited_ids(repo) == ["contact:17"]


def test_registration_is_audited_as_the_new_user():
    repo = Repository()
    register_user(repo, "ada", "ada@example.com")
    assert repo.audit == [("user:ada", "ada")]
    assert repo.get("user:ada") == User("user:ada", "ada", "ada@example.com")


def test_save_records_the_actor_it_is_given():
    repo = Repository()
    contact = Contact("contact:1", "Ann", "ann@example.com")
    repo.save(contact, "support")
    assert repo.audit == [("contact:1", "support")]
    assert repo.get("contact:1") == contact


def test_every_save_adds_an_entry_in_order():
    repo = Repository()
    register_user(repo, "ada", "ada@example.com")
    import_rows(repo, ROWS[:1])
    register_user(repo, "bob", "bob@example.com")
    assert audited_ids(repo) == ["user:ada", "contact:17", "user:bob"]
    assert repo.audit[0] == ("user:ada", "ada") and repo.audit[2] == ("user:bob", "bob")


def test_saving_an_entity_again_replaces_it_and_is_audited_again():
    repo = Repository()
    repo.save(Contact("contact:1", "Ann", "ann@example.com"), "support")
    repo.save(Contact("contact:1", "Ann Smith", "ann@example.com"), "importer")
    assert repo.get("contact:1") == Contact("contact:1", "Ann Smith", "ann@example.com")
    assert len(repo) == 1
    assert repo.audit == [("contact:1", "support"), ("contact:1", "importer")]
