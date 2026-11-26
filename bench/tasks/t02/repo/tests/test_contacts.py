from crm.contacts import Contact, greeting, sort_contacts


def test_contacts_are_sorted_by_last_name():
    contacts = [Contact("Grace Hopper", "grace@example.com"), Contact("Charles Babbage", "charles@example.com"),
                Contact("Ada Lovelace", "ada@example.com")]
    assert [contact.last_name for contact in sort_contacts(contacts)] == ["Babbage", "Hopper", "Lovelace"]


def test_greeting_uses_the_first_name():
    assert greeting(Contact("Ada Lovelace", "ada@example.com")) == "Dear Ada,"
