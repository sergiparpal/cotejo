import pytest

from mailer.addresses import domain_of, normalize_email


def test_surrounding_whitespace_is_removed():
    assert normalize_email("  ann@example.com\n") == "ann@example.com"


def test_domain_is_lowercased():
    assert normalize_email("ann@Example.COM") == "ann@example.com"


def test_address_without_at_sign():
    with pytest.raises(ValueError):
        normalize_email("ann.example.com")


def test_domain_of_an_address():
    assert domain_of(" bob@Mail.Example.org ") == "mail.example.org"


def test_local_part_keeps_its_case():
    assert normalize_email("John.Doe@Example.COM") == "John.Doe@example.com"
