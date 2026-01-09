"""
Web entry point for the game using Pyodide.
This module handles initialization and runs the async game loop.
"""

import asyncio
import os

# Create saves directory if it doesn't exist
os.makedirs('saves', exist_ok=True)


def init_pygame():
    """Initialize pygame and related systems."""
    import pygame
    import pygamepopup

    pygame.init()
    pygame.mixer.init()
    pygamepopup.init()

    return pygame


def init_fonts(pygame):
    """Initialize game fonts and configure pygame-popup."""
    from src.gui import fonts
    from src.services.language import STR_CLOSE

    fonts.init_fonts()

    import pygamepopup
    pygamepopup.configuration.set_info_box_title_font(fonts.fonts["MENU_TITLE_FONT"])
    pygamepopup.configuration.set_info_box_background("imgs/interface/PopUpMenu.png")
    pygamepopup.configuration.set_button_title_font(fonts.fonts["BUTTON_FONT"])
    pygamepopup.configuration.set_dynamic_button_title_font(fonts.fonts["BUTTON_FONT"])
    pygamepopup.configuration.set_button_background(
        "imgs/interface/MenuButtonInactiv.png",
        "imgs/interface/MenuButtonPreLight.png"
    )
    pygamepopup.configuration.set_text_element_font(fonts.fonts["ITEM_FONT"])
    pygamepopup.configuration.set_close_button_text(STR_CLOSE)

    return fonts


def init_display(pygame):
    """Create the game display window."""
    from src.constants import MAIN_WIN_WIDTH, MAIN_WIN_HEIGHT
    from src.services.language import STR_GAME_TITLE

    pygame.display.set_caption(STR_GAME_TITLE)
    screen = pygame.display.set_mode((MAIN_WIN_WIDTH, MAIN_WIN_HEIGHT))
    return screen


def init_game_data():
    """Load game data (races, classes, sprites)."""
    from src.game_entities.character import Character
    from src.game_entities.movable import Movable
    from src.gui import constant_sprites
    from src.services import load_from_xml_manager as loader
    from src.services import load_from_json_manager as json_loader

    Movable.init_constant_sprites()
    constant_sprites.init_constant_sprites()

    races = loader.load_races()
    classes = json_loader.load_classes()
    Character.init_data(races, classes)


def init_audio(pygame):
    """Initialize and start background music."""
    try:
        pygame.mixer.music.load(os.path.join("sound_fx", "soundtrack.ogg"))
        pygame.mixer.music.play(-1)
    except Exception as e:
        print(f"Music loading skipped: {e}")


def create_scene_manager(screen):
    """Create the main scene manager."""
    from src.services.scene_manager import SceneManager
    return SceneManager(screen)


async def game_loop(pygame, screen, scene_manager, fonts):
    """Run the main game loop asynchronously."""
    from src.constants import BLACK, FRAME_RATE
    from src.gui.tools import show_fps
    from src.services.scene_manager import QuitActionKind

    clock = pygame.time.Clock()
    action = QuitActionKind.CONTINUE

    while action == QuitActionKind.CONTINUE:
        screen.fill(BLACK)
        action = scene_manager.process_game_iteration()
        show_fps(screen, clock, fonts.fonts["FPS_FONT"])
        pygame.display.update()
        clock.tick(FRAME_RATE)
        # Yield control to browser
        await asyncio.sleep(0)

    return action


async def main():
    """Main entry point for web version."""
    print("Initializing pygame...")
    pygame = init_pygame()

    print("Loading fonts...")
    fonts = init_fonts(pygame)

    print("Creating display...")
    screen = init_display(pygame)

    print("Loading game data...")
    init_game_data()

    print("Initializing audio...")
    init_audio(pygame)

    print("Creating scene manager...")
    scene_manager = create_scene_manager(screen)

    print("Starting game loop...")
    await game_loop(pygame, screen, scene_manager, fonts)


# Export for use by JavaScript
__all__ = ['main', 'init_pygame', 'init_fonts', 'init_display',
           'init_game_data', 'init_audio', 'create_scene_manager', 'game_loop']
