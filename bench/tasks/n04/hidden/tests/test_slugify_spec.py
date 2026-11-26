from blogengine.slugs import slugify


def test_accents_are_removed():
    assert slugify("Crème Brûlée Recipe") == "creme-brulee-recipe"


def test_other_accented_letters():
    assert slugify("Mañana über alles") == "manana-uber-alles"
    assert slugify("Ça déjà vu") == "ca-deja-vu"


def test_accented_capitals():
    assert slugify("ÉTÉ À PARIS") == "ete-a-paris"


def test_punctuation_becomes_a_hyphen():
    assert slugify("Hello, World!") == "hello-world"
    assert slugify("  Hello, World!  ") == "hello-world"


def test_a_run_of_separators_becomes_one_hyphen():
    assert slugify("C++ & Python") == "c-python"
    assert slugify("C++ & Python:  a guide") == "c-python-a-guide"


def test_hyphens_in_the_title_are_collapsed_too():
    assert slugify("well-known -- tricks") == "well-known-tricks"


def test_no_hyphen_at_the_start_or_the_end():
    assert slugify("  -- Draft --  ") == "draft"
    assert slugify("(Updated) notes.") == "updated-notes"


def test_characters_without_an_ascii_letter_are_dropped():
    assert slugify("Tokyo 東京 guide") == "tokyo-guide"
    assert slugify("I ♥ Python 🐍") == "i-python"


def test_an_empty_title_gives_an_empty_slug():
    assert slugify("") == ""


def test_a_punctuation_only_title_gives_an_empty_slug():
    assert slugify("?!") == ""
    assert slugify(" ... ") == ""


def test_digits_are_kept():
    assert slugify("Top 10 tips for 2026") == "top-10-tips-for-2026"
