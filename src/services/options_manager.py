"""
Options management for game settings.
"""

import json
import logging
from typing import Any

from src.services.storage import load_data, save_data, data_exists

logger = logging.getLogger(__name__)

DEFAULT_OPTIONS = {
    "language": "en",
    "move_speed": 4,
    "screen_size": 1
}

OPTIONS_STORAGE_KEY = "options"


def load_options() -> dict[str, Any]:
    """
    Load options from storage. If no saved options exist, create the file with
    default options.

    Returns:
        Dictionary containing options
    """
    data = load_data(OPTIONS_STORAGE_KEY)
    if data:
        try:
            options_data = json.loads(data)
            logger.debug("Loaded options from storage")
            return options_data
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse options data: {e}")

    # No existing options - save defaults and return them
    logger.debug("Creating default options")
    defaults = DEFAULT_OPTIONS.copy()
    try:
        save_data(OPTIONS_STORAGE_KEY, json.dumps(defaults, indent=4))
    except Exception as e:
        logger.error(f"Failed to save default options: {e}")
    return defaults


# Module-level options state
options = load_options()


def get_option(option_name: str) -> Any:
    """
    Get the value of a specific option.

    Arguments:
        option_name -- Name of the option to retrieve

    Returns:
        Value of the specified option
    """
    return options[option_name]


def save_options() -> bool:
    """
    Save current options to storage.

    Returns:
        True if save was successful, False otherwise
    """
    try:
        data = json.dumps(options, indent=4)
        success = save_data(OPTIONS_STORAGE_KEY, data)
        if success:
            logger.debug("Options saved successfully")
        else:
            logger.error("Failed to save options")
        return success
    except (TypeError, ValueError) as e:
        logger.error(f"Failed to serialize options: {e}")
        return False


def set_option(option_name: str, value: Any, save: bool = True) -> None:
    """
    Set the value of a specific option.

    Arguments:
        option_name -- Name of the option to set
        value -- New value for the option
        save -- Whether to persist the change to storage (default True)
    """
    options[option_name] = value

    if save:
        save_options()
