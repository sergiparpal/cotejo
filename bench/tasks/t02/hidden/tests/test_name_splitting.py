from crm.contacts import Contact, greeting
from crm.names import display_name, split_name


def test_several_first_names_stay_together():
    assert split_name("Mary Ann Smith") == ("Mary Ann", "Smith")


def test_a_particle_keeps_belonging_to_the_last_name():
    assert split_name("Ludwig van Beethoven") == ("Ludwig", "van Beethoven")
    assert split_name("Leonardo da Vinci") == ("Leonardo", "da Vinci")


def test_several_first_names_and_several_particles():
    assert split_name("Juan Carlos de la Cruz") == ("Juan Carlos", "de la Cruz")


def test_several_first_names_and_one_particle():
    assert split_name("Jan Willem van Dijk") == ("Jan Willem", "van Dijk")


def test_first_and_last_name():
    assert split_name("Ada Lovelace") == ("Ada", "Lovelace")


def test_a_single_word_stays_the_first_name():
    assert split_name("Madonna") == ("Madonna", "")


def test_extra_spaces_are_ignored():
    assert split_name("  Mary   Ann  Smith ") == ("Mary Ann", "Smith")
    assert split_name(" Ludwig  van   Beethoven ") == ("Ludwig", "van Beethoven")


def test_display_name_with_several_first_names():
    assert display_name("Mary Ann Smith") == "Smith, Mary Ann"


def test_greeting_uses_every_first_name():
    assert greeting(Contact("Mary Ann Smith", "mary@example.com")) == "Dear Mary Ann,"
