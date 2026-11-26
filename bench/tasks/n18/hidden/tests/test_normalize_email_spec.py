import pytest

from mailer.addresses import normalize_email


def test_local_part_is_kept_as_written():
    assert normalize_email("Ann+News@Example.org") == "Ann+News@example.org"


def test_whitespace_is_trimmed_and_local_part_kept():
    assert normalize_email("\t Bob.Smith@MAIL.Example.com  ") == "Bob.Smith@mail.example.com"


def test_normal_address_is_unchanged():
    assert normalize_email("ann@example.com") == "ann@example.com"


def test_more_than_one_at_sign_raises():
    with pytest.raises(ValueError):
        normalize_email("ann@team@example.com")


def test_empty_local_part_raises():
    with pytest.raises(ValueError):
        normalize_email("@example.com")


def test_domain_without_a_dot_raises():
    with pytest.raises(ValueError):
        normalize_email("ann@localhost")
    with pytest.raises(ValueError):
        normalize_email("ann@")


def test_domain_starting_with_a_dot_raises():
    with pytest.raises(ValueError):
        normalize_email("ann@.example.com")


def test_domain_ending_with_a_dot_raises():
    with pytest.raises(ValueError):
        normalize_email("ann@example.com.")


def test_blank_address_raises():
    with pytest.raises(ValueError):
        normalize_email("   ")
