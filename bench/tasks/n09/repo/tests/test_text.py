from notes.text import word_count, wrap


def test_short_text_stays_on_one_line():
    assert wrap("hello world", 20) == ["hello world"]


def test_words_move_to_the_next_line():
    assert wrap("the quick brown fox", 10) == ["the quick", "brown fox"]


def test_a_line_may_be_exactly_the_width():
    assert wrap("abc def", 7) == ["abc def"]


def test_word_count():
    assert word_count("one two  three\nfour") == 4


def test_long_words_are_not_broken():
    text = "see https://example.com/docs/setup now"
    assert wrap(text, 10) == ["see", "https://example.com/docs/setup", "now"]
