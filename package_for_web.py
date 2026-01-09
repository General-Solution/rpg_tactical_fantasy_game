#!/usr/bin/env python3
"""
Script to package the game assets for web deployment with Pyodide.
Creates an assets.zip file containing all necessary game files.
"""

import os
import zipfile
from pathlib import Path

# Directories to completely exclude
EXCLUDE_DIRS = {
    '__pycache__',
    '.git',
    '.pytest_cache',
    '.venv',
    'venv',
    'build',
    'dist',
    'tests',
    'screenshots',
    'README',
    '.github',
}

# Files to exclude (exact match at any level)
EXCLUDE_FILES = {
    '.gitignore',
    '.gitattributes',
    '.python-version',
    'pyproject.toml',
    'uv.lock',
    'package_for_web.py',
    'assets.zip',
    'rpg-tactical-fantasy-game.tar',
    'index.html',
    'game_loader.js',
    'styles.css',
    'main.py',
}

# File extensions to exclude at root level only
EXCLUDE_ROOT_EXTENSIONS = {'.md', '.png', '.spec'}

# Files patterns to exclude (substring match)
EXCLUDE_PATTERNS = ['.pyc', '.pyo', '.egg-info']


def should_include_file(filepath: Path, relative_path: Path) -> bool:
    """Check if a file should be included in the package."""
    filename = filepath.name
    relative_str = str(relative_path)

    # Exclude specific files
    if filename in EXCLUDE_FILES:
        return False

    # Exclude by pattern
    for pattern in EXCLUDE_PATTERNS:
        if pattern in relative_str:
            return False

    # Exclude certain extensions at root level only
    if relative_path.parent == Path('.'):
        if filepath.suffix in EXCLUDE_ROOT_EXTENSIONS:
            return False

    return True


def should_include_dir(dirname: str) -> bool:
    """Check if a directory should be traversed."""
    return dirname not in EXCLUDE_DIRS


def create_web_package(source_dir: str = '.', output_file: str = 'assets.zip'):
    """
    Create a zip file containing all game assets for web deployment.

    Args:
        source_dir: The source directory containing the game files
        output_file: The output zip file name
    """
    source_path = Path(source_dir).resolve()
    output_path = source_path / output_file

    # Remove existing zip if present
    if output_path.exists():
        output_path.unlink()
        print(f"Removed existing {output_file}")

    files_added = 0
    total_size = 0

    with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(source_path):
            # Filter directories in place to prevent descending into excluded dirs
            dirs[:] = [d for d in dirs if should_include_dir(d)]

            for file in files:
                filepath = Path(root) / file
                relative_path = filepath.relative_to(source_path)

                if should_include_file(filepath, relative_path):
                    zipf.write(filepath, relative_path)
                    file_size = filepath.stat().st_size
                    total_size += file_size
                    files_added += 1

                    if files_added % 100 == 0:
                        print(f"  Added {files_added} files...")

    final_size = output_path.stat().st_size
    compression_ratio = (1 - final_size / total_size) * 100 if total_size > 0 else 0

    print(f"\nPackaging complete!")
    print(f"  Files added: {files_added}")
    print(f"  Original size: {total_size / 1024 / 1024:.2f} MB")
    print(f"  Compressed size: {final_size / 1024 / 1024:.2f} MB")
    print(f"  Compression ratio: {compression_ratio:.1f}%")
    print(f"  Output: {output_path}")


def verify_package(zip_file: str = 'assets.zip'):
    """Verify the created package contains essential files."""
    essential_files = [
        'main_web.py',
        'src/constants.py',
        'src/services/scene_manager.py',
        'src/game_entities/building.py',
        'src/gui/fonts.py',
        'data/races.xml',
        'data/characters.xml',
        'data/en/text.py',
        'data/en/fonts_description.py',
        'fonts/_bitmap_font____romulus_by_pix3m-d6aokem.ttf',
        'imgs/interface/PopUpMenu.png',
    ]

    missing_files = []

    with zipfile.ZipFile(zip_file, 'r') as zipf:
        namelist = zipf.namelist()

        for essential in essential_files:
            if essential not in namelist:
                missing_files.append(essential)

    if missing_files:
        print("\nWarning: Missing essential files:")
        for f in missing_files:
            print(f"  - {f}")
        return False
    else:
        print("\nVerification passed: All essential files present")
        return True


def list_package_contents(zip_file: str = 'assets.zip'):
    """List the contents of the package."""
    with zipfile.ZipFile(zip_file, 'r') as zipf:
        names = zipf.namelist()
        print(f"\nPackage contents ({len(names)} files):")

        # Group by directory
        dirs = {}
        for name in names:
            parts = name.split('/')
            if len(parts) > 1:
                top_dir = parts[0]
                if top_dir not in dirs:
                    dirs[top_dir] = 0
                dirs[top_dir] += 1
            else:
                if 'root' not in dirs:
                    dirs['root'] = 0
                dirs['root'] += 1

        for dir_name, count in sorted(dirs.items()):
            print(f"  {dir_name}/: {count} files")


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Package game for web deployment')
    parser.add_argument('--verify', action='store_true', help='Verify package after creation')
    parser.add_argument('--list', action='store_true', help='List package contents')
    parser.add_argument('--output', '-o', default='assets.zip', help='Output zip file name')

    args = parser.parse_args()

    print("Packaging game for web deployment...")
    print("=" * 50)

    create_web_package(output_file=args.output)

    if args.verify:
        verify_package(args.output)

    if args.list:
        list_package_contents(args.output)

    print("\n" + "=" * 50)
    print("To deploy:")
    print("  1. Copy index.html, game_loader.js, styles.css and assets.zip to your web server")
    print("  2. Serve with a web server (e.g., python -m http.server)")
    print("  3. Open index.html in a browser")
