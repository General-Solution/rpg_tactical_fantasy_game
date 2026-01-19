"""
Save state management for game saves.
"""

from collections.abc import Sequence
import logging
from datetime import datetime

from lxml import etree
from lxml.etree import Element

from src.game_entities.entity import Entity
from src.services.storage import load_data, save_data, list_data_keys

logger = logging.getLogger(__name__)

SAVE_KEY_PREFIX = "save_"


def get_save_key(slot_id: int) -> str:
    """Get the storage key for a save slot."""
    return f"{SAVE_KEY_PREFIX}{slot_id}"


def load_save_data(slot_id: int) -> str | None:
    """
    Load save data for a specific slot.

    Args:
        slot_id: The save slot number

    Returns:
        The XML save data as a string, or None if not found
    """
    key = get_save_key(slot_id)
    data = load_data(key)
    if data:
        logger.debug(f"Loaded save data from slot {slot_id}")
    else:
        logger.debug(f"No save data found for slot {slot_id}")
    return data


def list_save_slots() -> list[int]:
    """
    List all save slots that have data.

    Returns:
        List of slot IDs that have save data
    """
    keys = list_data_keys(SAVE_KEY_PREFIX)
    slots = []
    for key in keys:
        try:
            slot_id = int(key[len(SAVE_KEY_PREFIX):])
            slots.append(slot_id)
        except ValueError:
            logger.warning(f"Invalid save key format: {key}")
    return sorted(slots)


class SaveStateManager:
    """Manages serialization and persistence of game state."""

    def __init__(self, data):
        """
        Initialize the save state manager.

        Args:
            data: The level data to save
        """
        self.level = data
        self.tree = etree.Element("save")

    def save_game(self, slot_id: int) -> bool:
        """
        Save the current state of the game to the given slot in XML format.

        Args:
            slot_id: The save slot number

        Returns:
            True if save was successful, False otherwise
        """
        timestamp = etree.Element("timestamp")
        timestamp.text = datetime.now().strftime("%Y-%m-%d %H:%M")

        level = self._save_level()
        self.tree.append(timestamp)
        self.tree.append(level)

        xml_content = etree.tostring(self.tree, pretty_print=True, encoding="unicode")

        key = get_save_key(slot_id)
        success = save_data(key, xml_content)

        if success:
            logger.info(f"Game saved to slot {slot_id}")
        else:
            logger.error(f"Failed to save game to slot {slot_id}")

        return success

    def _save_level(self) -> Element:
        """
        Serialize level state to XML element.

        Returns:
            XML Element containing level data
        """
        level = etree.Element("level")

        # Save level identity
        index = etree.SubElement(level, "index")
        index.text = str(self.level.number)

        # Save game phase
        phase = etree.SubElement(level, "phase")
        phase.text = self.level.game_phase.name

        # Save turn if game has started
        if self.level.is_game_started:
            turn = etree.SubElement(level, "turn")
            turn.text = str(self.level.turn)

        # Save current entities stats and position
        entities = self._save_entities()
        level.append(entities)

        return level

    def _save_entities(self) -> Element:
        """
        Serialize all entities to XML element.

        Returns:
            XML Element containing all entity data
        """
        entities = etree.Element("entities")
        entities.extend(
            [
                self.save_collection("allies", "ally", self.level.entities.allies),
                self.save_collection("foes", "foe", self.level.entities.foes),
                self.save_collection(
                    "breakables", "breakable", self.level.entities.breakables
                ),
                self.save_collection("chests", "chest", self.level.entities.chests),
                self.save_collection(
                    "fountains", "fountain", self.level.entities.fountains
                ),
                self.save_collection(
                    "buildings", "building", self.level.entities.buildings
                ),
                self.save_collection("doors", "door", self.level.entities.doors),
                self.save_collection("players", "player", self.level.players),
                self.save_collection(
                    "escaped_players", "player", self.level.escaped_players
                ),
            ]
        )
        return entities

    @staticmethod
    def save_collection(
        collection_name: str, element_name: str, collection: Sequence[Entity]
    ) -> Element:
        """
        Serialize a collection of entities to XML element.

        Args:
            collection_name: Name for the container element
            element_name: Name for each entity element
            collection: Sequence of entities to serialize

        Returns:
            XML Element containing the collection
        """
        element = etree.Element(collection_name)
        element.extend([entity.save(element_name) for entity in collection])
        return element
