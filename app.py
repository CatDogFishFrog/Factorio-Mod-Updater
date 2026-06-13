import os
import sys
import threading
import dataclasses
import configparser
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import tkinter as tk
from tkinter import filedialog
import eel

from factorio_mod_manager.manager import ModManager
from factorio_mod_manager.logger import logger
from cli.cli_args import parse_cli_args

SETTINGS_FILE_PATH = "settings.ini"
DEFAULT_SETTINGS = {
    'Logging': {'level': 'INFO'},
    'Paths': {'mods': ''},
}

BUILT_IN_MODS = frozenset(["base", "core", "elevated-rails", "quality", "space-age"])


def load_settings(file_path: str) -> configparser.ConfigParser:
    config = configparser.ConfigParser()
    if os.path.exists(file_path):
        config.read(file_path)
    else:
        with open(file_path, 'w') as configfile:
            config.read_dict(DEFAULT_SETTINGS)
            config.write(configfile)
    return config


def save_setting(section: str, key: str, value: str):
    config = load_settings(SETTINGS_FILE_PATH)
    if not config.has_section(section):
        config.add_section(section)
    config.set(section, key, value)
    with open(SETTINGS_FILE_PATH, 'w') as configfile:
        config.write(configfile)


def _serialize(obj):
    """Recursively convert dataclass trees to JSON-safe dicts."""
    if dataclasses.is_dataclass(obj):
        result = {}
        for field in dataclasses.fields(obj):
            result[field.name] = _serialize(getattr(obj, field.name))
        return result
    elif isinstance(obj, list):
        return [_serialize(i) for i in obj]
    elif isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    elif isinstance(obj, datetime):
        return obj.isoformat()
    return obj


# --- ModManager init ---

config = load_settings(SETTINGS_FILE_PATH)
mods_dir = config.get("Paths", "mods", fallback="")
if not mods_dir or not os.path.exists(mods_dir):
    mods_dir = "."

mod_manager = ModManager(mods_dir=mods_dir, factorio_version="2.0", no_backup=False)


# --- Eel-exposed endpoints ---

@eel.expose
def get_initial_config():
    return {"mods_dir": mod_manager.mods_dir}


@eel.expose
def select_folder():
    root = tk.Tk()
    root.withdraw()
    root.wm_attributes('-topmost', 1)
    folder_path = filedialog.askdirectory(title="Select Factorio Mods Folder")
    if folder_path:
        global mod_manager
        mod_manager = ModManager(mods_dir=folder_path, factorio_version="2.0", no_backup=False)
        save_setting("Paths", "mods", folder_path)
    return folder_path


@eel.expose
def scan_local_mods():
    """Full re-scan. Returns serialized mod list. Use sparingly."""
    try:
        mods = mod_manager.scan_local_mods()
        return [_serialize(m) for m in mods]
    except Exception as e:
        logger.error(f"Error scanning mods: {e}")
        return []


@eel.expose
def sync_mods_background(mod_names=None):
    """Fetch remote data for specified mods (or all non-built-in) in parallel.
    
    Each completed fetch pushes an update to the frontend via eel.update_mod_card_js.
    If a mod fails to sync, it still pushes its current state so the tag updates.
    """
    def sync_task():
        if mod_names:
            names_to_fetch = [n for n in mod_names if n not in BUILT_IN_MODS]
        else:
            names_to_fetch = [n for n in mod_manager._mods if n not in BUILT_IN_MODS]

        # Ensure all target mods exist in state
        from factorio_mod_manager.models.mod_data import ModData
        for name in names_to_fetch:
            if name not in mod_manager._mods:
                mod_manager._mods[name] = ModData(name=name)

        def fetch_single(name):
            success = mod_manager.fetch_remote_data(name)
            mod = mod_manager.get_mod(name)
            if mod:
                eel.update_mod_card_js(_serialize(mod))()
            return success

        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = {executor.submit(fetch_single, name): name for name in names_to_fetch}
            for future in as_completed(futures):
                name = futures[future]
                try:
                    future.result()
                except Exception as e:
                    logger.error(f"Sync failed for {name}: {e}")

    thread = threading.Thread(target=sync_task, daemon=True)
    thread.start()


@eel.expose
def enable_mod_async(mod_name):
    """Enable a mod and return its updated serialized state."""
    mod_manager.enable_mod(mod_name)
    mod = mod_manager.get_mod(mod_name)
    return _serialize(mod) if mod else None


@eel.expose
def disable_mod_async(mod_name):
    """Disable a mod and return its updated serialized state."""
    mod_manager.disable_mod(mod_name)
    mod = mod_manager.get_mod(mod_name)
    return _serialize(mod) if mod else None


@eel.expose
def delete_mod_async(mod_name):
    """Fully delete a mod (archive + state). Returns True on success."""
    return mod_manager.delete_mod(mod_name)


@eel.expose
def install_latest_release(mod_name):
    """Install the latest release of a mod. Returns updated serialized mod or None."""
    try:
        if not mod_manager.get_mod(mod_name) or not mod_manager.get_mod(mod_name).remote_data:
            if mod_name not in mod_manager._mods:
                from factorio_mod_manager.models.mod_data import ModData
                mod_manager._mods[mod_name] = ModData(name=mod_name)
            mod_manager.fetch_remote_data(mod_name)

        mod = mod_manager.get_mod(mod_name)
        if mod and mod.remote_data:
            latest = mod.get_latest_remote_release()
            if latest:
                def progress_cb(downloaded, total):
                    eel.update_download_progress(mod_name, downloaded, total)()
                mod_manager.install_release(mod_name, latest, progress_cb)
                mod = mod_manager.get_mod(mod_name)
                return _serialize(mod) if mod else None
    except Exception as e:
        logger.error(f"Failed to install mod {mod_name}: {e}")
    return None


@eel.expose
def install_specific_release(mod_name, version):
    """Install a specific version of a mod. Returns updated serialized mod or None."""
    try:
        if not mod_manager.get_mod(mod_name) or not mod_manager.get_mod(mod_name).remote_data:
            if mod_name not in mod_manager._mods:
                from factorio_mod_manager.models.mod_data import ModData
                mod_manager._mods[mod_name] = ModData(name=mod_name)
            mod_manager.fetch_remote_data(mod_name)

        release = mod_manager.get_release_by_version(mod_name, version)
        if release:
            def progress_cb(downloaded, total):
                eel.update_download_progress(mod_name, downloaded, total)()
            mod_manager.install_release(mod_name, release, progress_cb)
            mod = mod_manager.get_mod(mod_name)
            return _serialize(mod) if mod else None
        else:
            logger.error(f"Version {version} not found for mod {mod_name}")
    except Exception as e:
        logger.error(f"Failed to install mod {mod_name} v{version}: {e}")
    return None


@eel.expose
def check_dependencies_async(mod_name):
    res = mod_manager.check_dependencies(mod_name)
    return {
        "missing": [str(d) for d in res["missing"]],
        "conflicts": res["conflicts"]
    }


@eel.expose
def download_and_install_dependencies_async(mod_name):
    try:
        mod_manager.download_and_install_dependencies(mod_name)
        return [_serialize(m) for m in mod_manager._mods.values()]
    except Exception as e:
        logger.error(f"Failed to fix dependencies: {e}")
        return None


def start_app():
    eel.init('ui')
    try:
        eel.start('index.html', size=(1200, 800), port=8000)
    except Exception as e:
        logger.error(f"Failed to start Eel app: {e}")
        eel.start('index.html', mode='default', size=(1200, 800), port=8000)


if __name__ == '__main__':
    start_app()
