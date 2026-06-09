import json
import os
import re
import zipfile
from typing import List, Optional

from exceptions.exceptions import ModProcessingError
from models.game_mod import GameMod, Release
from utils.singleton_console import ConsoleSingleton

console = ConsoleSingleton()


class ModFileRecognizer:
    """Identifies and processes mod files in the Factorio directory."""

    STANDARD_MODS = {"base", "elevated-rails", "quality", "space-age"}

    @staticmethod
    def parse_mod_list_json(mods_dir_path: str, ignore_mods: Optional[List[str]] = None) -> List[GameMod]:
        """
        Reads 'mod-list.json' and returns a list of GameMods, excluding ignored mods.

        Args:
            mods_dir_path (str): Path to the directory containing 'mod-list.json'.
            ignore_mods (Optional[List[str]]): List of mod names to ignore.

        Returns:
            List[GameMod]: List of GameMod instances.

        Raises:
            ValueError: If 'mod-list.json' does not exist or has an invalid format.
        """
        if ignore_mods is None:
            ignore_mods = []

        mod_list_path = os.path.join(mods_dir_path, "mod-list.json")
        if not os.path.isfile(mod_list_path):
            raise ValueError(f"File mod-list.json does not exist in {mods_dir_path}.")

        with open(mod_list_path, "r", encoding="utf-8") as f:
            mod_list_data = json.load(f)

        ignored_mods_set = set(ignore_mods).union(ModFileRecognizer.STANDARD_MODS)
        mods = [
            GameMod(name=mod["name"])
            for mod in mod_list_data.get("mods", [])
            if mod["name"] not in ignored_mods_set
        ]

        return mods

    @staticmethod
    def find_mod_files(mod_name: str, mods_dir_path: str) -> List[str]:
        """
        Finds all zip archives for a mod matching the pattern '{mod_name}_{version}.zip'.

        Args:
            mod_name (str): The name of the mod.
            mods_dir_path (str): Path to the directory containing mod files.

        Returns:
            List[str]: List of absolute paths to the found files.

        Raises:
            ModProcessingError: If the directory does not exist.
        """
        pattern = re.compile(rf"{re.escape(mod_name)}_\d+\.\d+\.\d+\.zip")
        try:
            return [
                os.path.join(mods_dir_path, f)
                for f in os.listdir(mods_dir_path) if pattern.match(f)
            ]
        except FileNotFoundError:
            raise ModProcessingError(f"Directory {mods_dir_path} does not exist.")

    @staticmethod
    def _read_version_from_zip(zip_path: str) -> str:
        """
        Reads the mod version from info.json inside the zip archive using zipfile.

        Args:
            zip_path (str): Path to the mod's zip archive.

        Returns:
            str: Version string (e.g., '1.2.3').

        Raises:
            ModProcessingError: If info.json is not found or has an invalid format.
        """
        try:
            with zipfile.ZipFile(zip_path) as zf:
                info_files = [n for n in zf.namelist() if n.endswith("info.json")]
                if not info_files:
                    raise ModProcessingError(f"info.json not found inside {zip_path}")
                data = json.loads(zf.read(info_files[0]))
                return data["version"]
        except (zipfile.BadZipFile, KeyError, json.JSONDecodeError) as e:
            raise ModProcessingError(f"Failed to read info.json from {zip_path}: {e}")

    @staticmethod
    def process_mod_file(mod: GameMod, mods_dir_path: str) -> GameMod:
        """
        Processes a GameMod instance by finding its zip files and reading versions from info.json.

        Args:
            mod (GameMod): The GameMod instance to process.
            mods_dir_path (str): Path to the mods directory.

        Returns:
            GameMod: The updated GameMod instance with release information.
        """
        mod_zip_files = ModFileRecognizer.find_mod_files(mod.name, mods_dir_path)

        if not mod_zip_files:
            console.warning(
                f"No .zip files found for mod '{mod.name}'. "
                f"It is listed in mod-list.json but has no corresponding archive."
            )
            return mod

        for mod_file_path in mod_zip_files:
            try:
                mod_file_name = os.path.basename(mod_file_path)
                mod_version = ModFileRecognizer._read_version_from_zip(mod_file_path)
                release = Release(
                    file_name=mod_file_name,
                    version=mod_version
                )
                mod.add_release(release)
            except ModProcessingError as e:
                console.error(f"Error processing file '{mod_file_path}': {e}")

        return mod

    @staticmethod
    def process_mod_files(mods: List[GameMod], mods_dir_path: str) -> List[GameMod]:
        """
        Processes a list of GameMods, reading versions from their zip archives.

        Args:
            mods (List[GameMod]): List of GameMod instances.
            mods_dir_path (str): Path to the mods directory.

        Returns:
            List[GameMod]: The updated list of GameMods.

        Raises:
            ValueError: On critical processing error.
        """
        try:
            for mod in mods:
                try:
                    ModFileRecognizer.process_mod_file(mod, mods_dir_path)
                except ModProcessingError as e:
                    console.error(f"Error processing mod '{mod.name}': {e}")
                except Exception as e:
                    console.error(f"Unexpected error with mod '{mod.name}': {e}")
        except Exception as e:
            raise ValueError("A critical error occurred during mod processing.") from e

        return mods


def get_mods_list(mods_dir_path: str, ignore_mods: Optional[List[str]] = None) -> List[GameMod]:
    """
    Retrieves the list of installed mods and populates them with version info from zip archives.

    Args:
        mods_dir_path (str): Path to the mods directory.
        ignore_mods (Optional[List[str]]): List of mod names to ignore.

    Returns:
        List[GameMod]: List of GameMod instances.

    Raises:
        ValueError: If parsing mod-list.json fails or a critical error occurs.
    """
    try:
        console.info("Reading mod list from mod-list.json...")
        mods = ModFileRecognizer.parse_mod_list_json(mods_dir_path, ignore_mods)
        console.info("Reading mod versions from zip archives...")
        return ModFileRecognizer.process_mod_files(mods, mods_dir_path)
    except ValueError as e:
        console.error("Error while retrieving mods list.")
        raise e
