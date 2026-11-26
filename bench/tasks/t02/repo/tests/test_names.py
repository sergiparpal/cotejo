from crm.names import display_name, initials, split_name


def test_first_and_last_name():
    assert split_name("Ada Lovelace") == ("Ada", "Lovelace")


def test_surname_particles_belong_to_the_last_name():
    assert split_name("Ludwig van Beethoven") == ("Ludwig", "van Beethoven")


def test_several_first_names_stay_together():
    assert split_name("Mary Ann Smith") == ("Mary Ann", "Smith")


def test_display_name_puts_the_last_name_first():
    assert display_name("Ada Lovelace") == "Lovelace, Ada"


def test_initials():
    assert initials("Grace Hopper") == "G.H."
