"""Settings of the application: defaults, overridden by APP_* environment variables."""

from collections.abc import Mapping
from typing import Any

PREFIX = "APP_"


def variable_name(key: str) -> str:
    """The environment variable that overrides a setting, such as APP_DEBUG for debug."""
    return PREFIX + key.upper()


def load_settings(defaults: dict[str, Any], environ: Mapping[str, str]) -> dict[str, Any]:
    """Return the settings: each default, unless its variable is set in environ.

    The value of the variable is converted to the type of the default.
    """
    settings = dict(defaults)
    for key, default in defaults.items():
        name = variable_name(key)
        if name in environ:
            settings[key] = type(default)(environ[name])
    return settings
