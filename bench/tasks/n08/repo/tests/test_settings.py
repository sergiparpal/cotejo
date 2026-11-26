from appconfig.settings import load_settings, variable_name

DEFAULTS = {"name": "shop", "port": 8000, "timeout": 2.5, "debug": True}


def test_variable_names():
    assert variable_name("debug") == "APP_DEBUG"
    assert variable_name("log_level") == "APP_LOG_LEVEL"


def test_defaults_when_nothing_is_set():
    assert load_settings(DEFAULTS, {}) == DEFAULTS


def test_a_string_is_overridden():
    assert load_settings(DEFAULTS, {"APP_NAME": "outlet"})["name"] == "outlet"


def test_an_integer_is_converted():
    assert load_settings(DEFAULTS, {"APP_PORT": "9000"})["port"] == 9000


def test_unrelated_variables_are_ignored():
    environ = {"PATH": "/usr/bin", "APP_COLOUR": "blue"}
    assert load_settings(DEFAULTS, environ) == DEFAULTS


def test_false_turns_debug_off():
    assert load_settings(DEFAULTS, {"APP_DEBUG": "false"})["debug"] is False
