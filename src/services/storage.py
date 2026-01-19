"""
Platform-agnostic storage abstraction.

This module provides a clean interface for saving and loading data that works
across desktop (filesystem) and web (localStorage) environments. The storage
layer handles all platform-specific details, allowing callers to save/load
without knowing about the underlying storage mechanism.
"""

import logging
import os
import sys
from abc import ABC, abstractmethod
from typing import Optional

logger = logging.getLogger(__name__)

# Storage configuration
SAVES_DIRECTORY = "saves"
STORAGE_KEY_PREFIX = "rpgtfg_"


def is_web_environment() -> bool:
    """Check if running in a web/Pyodide environment."""
    return sys.platform == "emscripten" or "pyodide" in sys.modules


class StorageBackend(ABC):
    """Abstract base class for storage backends."""

    @abstractmethod
    def save(self, key: str, data: str) -> bool:
        """
        Save string data with the given key.

        Args:
            key: The storage key (e.g., "save_0", "options")
            data: The string data to store

        Returns:
            True if save was successful, False otherwise
        """
        pass

    @abstractmethod
    def load(self, key: str) -> Optional[str]:
        """
        Load string data for the given key.

        Args:
            key: The storage key

        Returns:
            The stored string data, or None if not found
        """
        pass

    @abstractmethod
    def delete(self, key: str) -> bool:
        """
        Delete data for the given key.

        Args:
            key: The storage key

        Returns:
            True if deletion was successful, False otherwise
        """
        pass

    @abstractmethod
    def exists(self, key: str) -> bool:
        """
        Check if data exists for the given key.

        Args:
            key: The storage key

        Returns:
            True if data exists, False otherwise
        """
        pass

    @abstractmethod
    def list_keys(self, prefix: str = "") -> list[str]:
        """
        List all storage keys, optionally filtered by prefix.

        Args:
            prefix: Optional prefix to filter keys (e.g., "save_")

        Returns:
            List of matching keys
        """
        pass


class FileSystemStorage(StorageBackend):
    """Storage backend using the local filesystem."""

    def __init__(self, base_directory: str = SAVES_DIRECTORY):
        self.base_directory = base_directory
        self._ensure_directory()

    def _ensure_directory(self) -> None:
        """Ensure the storage directory exists."""
        try:
            os.makedirs(self.base_directory, exist_ok=True)
        except OSError as e:
            logger.error(f"Failed to create storage directory '{self.base_directory}': {e}")

    def _get_filepath(self, key: str) -> str:
        """Get the full filepath for a storage key."""
        if key == "options":
            extension = ".json"
        else:
            extension = ".xml"
        return os.path.join(self.base_directory, f"{key}{extension}")

    def save(self, key: str, data: str) -> bool:
        filepath = self._get_filepath(key)
        try:
            self._ensure_directory()
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(data)
            logger.debug(f"Saved data to '{filepath}'")
            return True
        except OSError as e:
            logger.error(f"Failed to save to '{filepath}': {e}")
            return False

    def load(self, key: str) -> Optional[str]:
        filepath = self._get_filepath(key)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = f.read()
            logger.debug(f"Loaded data from '{filepath}'")
            return data
        except FileNotFoundError:
            logger.debug(f"File not found: '{filepath}'")
            return None
        except OSError as e:
            logger.error(f"Failed to load from '{filepath}': {e}")
            return None

    def delete(self, key: str) -> bool:
        filepath = self._get_filepath(key)
        try:
            os.remove(filepath)
            logger.debug(f"Deleted '{filepath}'")
            return True
        except FileNotFoundError:
            logger.debug(f"File not found for deletion: '{filepath}'")
            return True  # Consider non-existent file as successful deletion
        except OSError as e:
            logger.error(f"Failed to delete '{filepath}': {e}")
            return False

    def exists(self, key: str) -> bool:
        filepath = self._get_filepath(key)
        return os.path.isfile(filepath)

    def list_keys(self, prefix: str = "") -> list[str]:
        keys = []
        try:
            if not os.path.isdir(self.base_directory):
                return keys
            for filename in os.listdir(self.base_directory):
                key = os.path.splitext(filename)[0]
                if prefix == "" or key.startswith(prefix):
                    keys.append(key)
        except OSError as e:
            logger.error(f"Failed to list keys in '{self.base_directory}': {e}")
        return keys


class LocalStorageBackend(StorageBackend):
    """Storage backend using browser localStorage via Pyodide."""

    def __init__(self):
        self._storage = self._get_storage()

    def _get_storage(self):
        """Get the JavaScript localStorage bridge."""
        try:
            import js
            return js.globalThis.gameStorage
        except (ImportError, AttributeError) as e:
            logger.error(f"Failed to access localStorage bridge: {e}")
            return None

    def save(self, key: str, data: str) -> bool:
        if not self._storage:
            logger.error("localStorage bridge not available")
            return False
        try:
            result = self._storage.setItem(key, data)
            if result:
                logger.debug(f"Saved '{key}' to localStorage")
            else:
                logger.error(f"Failed to save '{key}' to localStorage")
            return bool(result)
        except Exception as e:
            logger.error(f"Exception saving '{key}' to localStorage: {e}")
            return False

    def load(self, key: str) -> Optional[str]:
        if not self._storage:
            logger.error("localStorage bridge not available")
            return None
        try:
            data = self._storage.getItem(key)
            if data:
                logger.debug(f"Loaded '{key}' from localStorage")
            else:
                logger.debug(f"Key '{key}' not found in localStorage")
            return data
        except Exception as e:
            logger.error(f"Exception loading '{key}' from localStorage: {e}")
            return None

    def delete(self, key: str) -> bool:
        if not self._storage:
            logger.error("localStorage bridge not available")
            return False
        try:
            result = self._storage.removeItem(key)
            logger.debug(f"Deleted '{key}' from localStorage")
            return bool(result)
        except Exception as e:
            logger.error(f"Exception deleting '{key}' from localStorage: {e}")
            return False

    def exists(self, key: str) -> bool:
        return self.load(key) is not None

    def list_keys(self, prefix: str = "") -> list[str]:
        if not self._storage:
            logger.error("localStorage bridge not available")
            return []
        try:
            all_keys = list(self._storage.getAllKeys())
            if prefix:
                return [k for k in all_keys if k.startswith(prefix)]
            return all_keys
        except Exception as e:
            logger.error(f"Exception listing keys from localStorage: {e}")
            return []


# Module-level storage instance (lazy initialization)
_storage_instance: Optional[StorageBackend] = None


def get_storage() -> StorageBackend:
    """
    Get the appropriate storage backend for the current environment.

    Returns a singleton instance of either LocalStorageBackend (web) or
    FileSystemStorage (desktop).
    """
    global _storage_instance
    if _storage_instance is None:
        if is_web_environment():
            _storage_instance = LocalStorageBackend()
            logger.info("Using localStorage backend")
        else:
            _storage_instance = FileSystemStorage()
            logger.info("Using filesystem backend")
    return _storage_instance


# Convenience functions for direct use
def save_data(key: str, data: str) -> bool:
    """Save string data with the given key."""
    return get_storage().save(key, data)


def load_data(key: str) -> Optional[str]:
    """Load string data for the given key."""
    return get_storage().load(key)


def delete_data(key: str) -> bool:
    """Delete data for the given key."""
    return get_storage().delete(key)


def data_exists(key: str) -> bool:
    """Check if data exists for the given key."""
    return get_storage().exists(key)


def list_data_keys(prefix: str = "") -> list[str]:
    """List all storage keys, optionally filtered by prefix."""
    return get_storage().list_keys(prefix)
