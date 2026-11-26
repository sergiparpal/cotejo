from notes.text import wrap


def test_a_long_word_goes_alone_on_its_own_line():
    text = "see https://example.com/docs/setup now"
    assert wrap(text, 10) == ["see", "https://example.com/docs/setup", "now"]


def test_a_long_word_at_the_start_or_the_end():
    assert wrap("supercalifragilistic is long", 8) == ["supercalifragilistic", "is long"]
    assert wrap("so long supercalifragilistic", 8) == ["so long", "supercalifragilistic"]


def test_two_long_words_in_a_row():
    assert wrap("a abcdefghijk lmnopqrstuv b", 5) == ["a", "abcdefghijk", "lmnopqrstuv", "b"]


def test_a_word_as_long_as_the_width_fits():
    assert wrap("abcdefgh ij", 8) == ["abcdefgh", "ij"]


def test_lines_are_filled_greedily():
    assert wrap("aa bb cc dd ee", 5) == ["aa bb", "cc dd", "ee"]


def test_runs_of_whitespace_count_as_one_space():
    assert wrap("one  two\tthree\nfour", 40) == ["one two three four"]
    assert wrap("one   two", 7) == ["one two"]


def test_paragraphs_are_separated_by_an_empty_string():
    assert wrap("a b\n\nc", 10) == ["a b", "", "c"]


def test_each_paragraph_is_wrapped_on_its_own():
    text = "First paragraph here.\n\nSecond one."
    assert wrap(text, 12) == ["First", "paragraph", "here.", "", "Second one."]


def test_several_blank_lines_separate_two_paragraphs_once():
    assert wrap("one\n\n\n\ntwo", 10) == ["one", "", "two"]


def test_a_single_newline_does_not_start_a_paragraph():
    assert wrap("one\ntwo", 10) == ["one two"]


def test_paragraphs_and_a_long_word():
    text = "a b\n\nhttps://example.com/x\n\nd e f"
    assert wrap(text, 3) == ["a b", "", "https://example.com/x", "", "d e", "f"]


def test_an_empty_text_gives_no_lines():
    assert wrap("", 10) == []
