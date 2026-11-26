import pytest

from appconfig.settings import load_settings

DEFAULTS = {"name": "shop", "port": 8000, "timeout": 2.5, "debug": True, "cache": False}


def debug_with(value: str):
    return load_settings(DEFAULTS, {"APP_DEBUG": value})["debug"]


def cache_with(value: str):
    return load_settings(DEFAULTS, {"APP_CACHE": value})["cache"]


def test_false_turns_debug_off():
    assert debug_with("false") is False


def test_every_spelling_of_true():
    for value in ["true", "1", "yes", "on"]:
        assert cache_with(value) is True, value


def test_every_spelling_of_false():
    for value in ["false", "0", "no", "off"]:
        assert debug_with(value) is False, value


def test_booleans_ignore_case():
    assert debug_with("FALSE") is False
    assert debug_with("Off") is False
    assert cache_with("Yes") is True
    assert cache_with("TRUE") is True


def test_any_other_boolean_value_raises_naming_the_variable():
    for value in ["maybe", "2", "", "enabled", "y", "f"]:
        with pytest.raises(ValueError, match="APP_DEBUG"):
            debug_with(value)


def test_an_integer_is_parsed():
    port = load_settings(DEFAULTS, {"APP_PORT": "9000"})["port"]
    assert port == 9000 and type(port) is int


def test_an_integer_that_does_not_parse_raises_naming_the_variable():
    for value in ["80a", "2.5", ""]:
        with pytest.raises(ValueError, match="APP_PORT"):
            load_settings(DEFAULTS, {"APP_PORT": value})


def test_a_float_is_parsed():
    timeout = load_settings(DEFAULTS, {"APP_TIMEOUT": "0.75"})["timeout"]
    assert timeout == 0.75 and type(timeout) is float


def test_a_float_that_does_not_parse_raises_naming_the_variable():
    with pytest.raises(ValueError, match="APP_TIMEOUT"):
        load_settings(DEFAULTS, {"APP_TIMEOUT": "soon"})


def test_a_string_is_kept_as_it_is():
    assert load_settings(DEFAULTS, {"APP_NAME": "  My Shop, 2nd "})["name"] == "  My Shop, 2nd "


def test_variables_without_a_matching_key_are_ignored():
    environ = {"APP_COLOUR": "blue", "DEBUG": "false", "PORT": "1"}
    assert load_settings(DEFAULTS, environ) == DEFAULTS


def test_the_defaults_are_not_modified():
    defaults = dict(DEFAULTS)
    load_settings(defaults, {"APP_DEBUG": "no", "APP_PORT": "9000", "APP_NAME": "outlet"})
    assert defaults == DEFAULTS
