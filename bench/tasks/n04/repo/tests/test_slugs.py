from datetime import date

from blogengine.slugs import post_path, slugify, unique_slug


def test_lowercase_words_joined_by_hyphens():
    assert slugify("My First Post") == "my-first-post"


def test_digits_are_kept():
    assert slugify("Top 10 tips for 2026") == "top-10-tips-for-2026"


def test_post_path_has_the_month_and_the_slug():
    assert post_path(date(2026, 3, 9), "Spring Is Here") == "/2026/03/spring-is-here/"


def test_unique_slug_adds_a_number():
    assert unique_slug("Hello", {"hello", "hello-2"}) == "hello-3"


def test_accents_are_removed():
    assert slugify("Crème Brûlée Recipe") == "creme-brulee-recipe"
