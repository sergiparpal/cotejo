import pytest

from pkgtools.versions import compare_versions

SEMVER_EXAMPLE = [
    "1.0.0-alpha",
    "1.0.0-alpha.1",
    "1.0.0-alpha.beta",
    "1.0.0-beta",
    "1.0.0-beta.2",
    "1.0.0-beta.11",
    "1.0.0-rc.1",
    "1.0.0",
]


def test_release_is_greater_than_its_prereleases():
    assert compare_versions("1.0.0", "1.0.0-rc.1") == 1
    assert compare_versions("2.1.0-beta", "2.1.0") == -1


def test_prerelease_of_a_later_version_is_greater():
    assert compare_versions("1.0.1-alpha", "1.0.0") == 1
    assert compare_versions("1.0.0", "1.0.1-alpha") == -1


def test_numeric_identifiers_compare_as_numbers():
    assert compare_versions("1.0.0-beta.2", "1.0.0-beta.11") == -1
    assert compare_versions("1.0.0-rc.10", "1.0.0-rc.9") == 1


def test_numeric_identifiers_are_lower_than_alphanumeric_ones():
    assert compare_versions("1.0.0-alpha.1", "1.0.0-alpha.beta") == -1
    assert compare_versions("1.0.0-alpha", "1.0.0-1") == 1


def test_alphanumeric_identifiers_compare_in_ascii_order():
    assert compare_versions("1.0.0-alpha", "1.0.0-beta") == -1
    assert compare_versions("1.0.0-RC", "1.0.0-beta") == -1


def test_more_identifiers_win_when_the_leading_ones_are_equal():
    assert compare_versions("1.0.0-alpha", "1.0.0-alpha.1") == -1
    assert compare_versions("1.0.0-alpha.1.2", "1.0.0-alpha.1") == 1


def test_semver_precedence_example():
    for lower, higher in zip(SEMVER_EXAMPLE, SEMVER_EXAMPLE[1:]):
        assert compare_versions(lower, higher) == -1, (lower, higher)
        assert compare_versions(higher, lower) == 1, (higher, lower)


def test_equal_prereleases():
    assert compare_versions("1.0.0-rc.1", "1.0.0-rc.1") == 0


def test_build_metadata_is_ignored():
    assert compare_versions("1.0.0+build.1", "1.0.0+build.2") == 0
    assert compare_versions("1.0.0-alpha+001", "1.0.0-alpha") == 0
    assert compare_versions("1.0.0+20130313144700", "1.0.0-beta") == 1


def test_core_numbers_compare_as_numbers():
    assert compare_versions("2.0.0", "10.0.0") == -1
    assert compare_versions("1.2.10", "1.2.9") == 1


def test_malformed_versions_raise():
    for text in ("1.0", "1.0.0.0", "v1.0.0", "1.0.0-", ""):
        with pytest.raises(ValueError):
            compare_versions(text, "1.0.0")
        with pytest.raises(ValueError):
            compare_versions("1.0.0", text)
