import pytest

from pkgtools.versions import compare_versions, parse_version


def test_parse_version():
    assert parse_version("1.4.2-rc.1+build.5") == (1, 4, 2, "rc.1")


def test_numbers_compare_as_numbers():
    assert compare_versions("1.10.0", "1.9.0") == 1
    assert compare_versions("1.9.0", "1.10.0") == -1


def test_equal_versions():
    assert compare_versions("2.3.4", "2.3.4") == 0


def test_malformed_version():
    with pytest.raises(ValueError):
        compare_versions("1.2", "1.2.0")


def test_prerelease_comes_before_its_release():
    assert compare_versions("1.0.0-alpha", "1.0.0") == -1
