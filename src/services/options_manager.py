import pathlib
import os
import json
import sys
from typing import Any

DEFAULT_OPTIONS = {
    "language": "en",
    "move_speed": 4,
    "screen_size": 1
}

options_path = pathlib.Path("saves/options.json")


def is_web_environment() -> bool:
    """Check if running in a web/Pyodide environment."""
    return sys.platform == "emscripten" or "pyodide" in sys.modules


def load_options():
    """
    Load options from options.json file. If the file does not exist, create it with default options.
    In web environment, gracefully handle filesystem limitations.

    Returns:
    Dictionary containing options
    """
    try:
        if options_path.is_file():
            with open(options_path, "r", encoding="utf-8") as options_file:
                options_data = json.load(options_file)
                return options_data
        else:
            os.makedirs("saves", exist_ok=True)
            with open(options_path, "w", encoding="utf-8") as options_file:
                json.dump(DEFAULT_OPTIONS, options_file, indent=4)
            return DEFAULT_OPTIONS
    except (OSError, IOError):
        # In web environment or when filesystem unavailable, use defaults
        if is_web_environment():
            print("Web environment: Using default options")
        return DEFAULT_OPTIONS.copy()


options = load_options()


def get_option(option_name: str):
    """
    Get the value of a specific option.

    Arguments:
    option_name -- Name of the option to retrieve

    Returns:
    Value of the specified option
    """
    return options[option_name]


def save_options():
    """
    Save current options to options.json file.
    In web environment, this may silently fail.
    """
    try:
        os.makedirs("saves", exist_ok=True)
        with open(options_path, "w", encoding="utf-8") as options_file:
            json.dump(options, options_file, indent=4)
    except (OSError, IOError):
        # In web environment, saves are not persistent
        if is_web_environment():
            print("Web environment: Options not persisted")


def set_option(option_name: str, value: Any, save: bool = True):
    """
    Set the value of a specific option.

    Arguments:
    option_name -- Name of the option to set
    value -- New value for the option
    """
    options[option_name] = value

    if save:
        save_options()
