from phonebook.contacts import Contact, search

CONTACTS = [
    Contact("Marta", "Evans", "+34 600 100 001"),
    Contact("Eve", "Smith", "+34 600 100 002"),
    Contact("adam", "Smith", "+34 600 100 003"),
    Contact("Joan", "de Groot", "+34 600 100 004"),
    Contact("Lucas", "Martin", "+34 600 100 005"),
    Contact("Martin", "Martinez", "+34 600 100 006"),
    Contact("Bea", "Ortiz", "+34 600 100 007"),
]


def names(contacts):
    return [contact.name for contact in contacts]


def test_matches_the_start_of_the_last_name():
    assert names(search(CONTACTS, "Ort")) == ["Bea Ortiz"]


def test_matching_ignores_case():
    assert names(search(CONTACTS, "BEA")) == ["Bea Ortiz"]
    assert names(search(CONTACTS, "DE")) == ["Joan de Groot"]


def test_first_and_last_name_matches_are_listed_once_and_sorted_together():
    assert names(search(CONTACTS, "mart")) == ["Marta Evans", "Lucas Martin", "Martin Martinez"]


def test_sorting_by_last_name_ignores_case():
    contacts = [Contact("Eva", "Evans", "+34 600 200 001"), Contact("Eli", "de Groot", "+34 600 200 002")]
    assert names(search(contacts, "e")) == ["Eli de Groot", "Eva Evans"]


def test_same_last_name_sorts_by_first_name_ignoring_case():
    assert names(search(CONTACTS, "smith")) == ["adam Smith", "Eve Smith"]


def test_empty_query_returns_every_contact_sorted():
    assert names(search(CONTACTS, "")) == [
        "Joan de Groot", "Marta Evans", "Lucas Martin", "Martin Martinez", "Bea Ortiz", "adam Smith", "Eve Smith",
    ]


def test_does_not_match_the_middle_of_a_name():
    assert search(CONTACTS, "artin") == []
