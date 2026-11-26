from phonebook.contacts import Contact, load_contacts, search

CONTACTS = [
    Contact("Bruno", "Zapata", "+34 600 000 001"),
    Contact("Ana", "Vidal", "+34 600 000 002"),
    Contact("Ana", "Bosch", "+34 600 000 003"),
    Contact("Carla", "Mora", "+34 600 000 004"),
]


def test_load_contacts():
    text = "# family\nAna ; Bosch ; +34 600 000 003\n\nCarla;Mora;+34 600 000 004\n"
    assert load_contacts(text) == [CONTACTS[2], CONTACTS[3]]


def test_finds_contacts_by_the_start_of_the_first_name():
    assert [contact.name for contact in search(CONTACTS, "Car")] == ["Carla Mora"]


def test_no_match_gives_an_empty_list():
    assert search(CONTACTS, "Xavi") == []


def test_results_are_sorted_by_last_name():
    assert [contact.name for contact in search(CONTACTS, "Ana")] == ["Ana Bosch", "Ana Vidal"]
