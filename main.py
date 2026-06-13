import os
from typing import List
import configparser

from cli.cli_args import parse_cli_args
from factorio_mod_manager.utils import is_newer
from factorio_mod_manager.manager import ModManager
from factorio_mod_manager.models.mod_data import ModData
from factorio_mod_manager.logger import logger

SETTINGS_FILE_PATH = "settings.ini"
DEFAULT_SETTINGS = {
    'Logging': {'level': 'INFO'},
    'Paths': {'mods': ''},
    'IgnoreList': {'ignore_list_file_path': 'ignore_mods.txt'}
}

def load_settings(file_path: str, skip_prompt: bool = False) -> configparser.ConfigParser:
    config = configparser.ConfigParser()
    if not os.path.exists(file_path):
        with open(file_path, 'w') as configfile:
            config.read_dict(DEFAULT_SETTINGS)
            config.write(configfile)
        logger.warning(f"Settings file created at {os.path.abspath(file_path)} with default values. Please verify.")
        if not skip_prompt:
            wait_for_user_confirmation("If you want to modify the settings file, edit it and press Enter to continue.")
    else:
        config.read(file_path)
    return config

def load_ignore_list(ignore_list_file_path: str) -> List[str]:
    ignore_list = []
    if os.path.exists(ignore_list_file_path):
        with open(ignore_list_file_path, 'r') as file:
            ignore_list = [line.strip() for line in file if line.strip()]
        logger.debug(f"Ignore list loaded with {len(ignore_list)} entries.")
    else:
        with open(ignore_list_file_path, 'w') as file:
            file.write("base\nquality\nelevated-rails\nspace-age\n")
        logger.warning(f"Ignore list file created at {os.path.abspath(ignore_list_file_path)} with default entries.")
        ignore_list = ["base", "quality", "elevated-rails", "space-age"]
    return ignore_list

def wait_for_user_confirmation(prompt: str):
    print(prompt)
    input() 

def main():
    args = parse_cli_args()

    config = load_settings(SETTINGS_FILE_PATH, skip_prompt=args.yes)
    # The config log level can be integrated into logger if needed, but for now we rely on the default logger config.

    mods_folder_path = args.mods_path or config.get("Paths", "mods", fallback=DEFAULT_SETTINGS['Paths']['mods'])
    if not os.path.exists(mods_folder_path):
        logger.error(f"Mods directory does not exist: {os.path.abspath(mods_folder_path)}")
        return
        
    ignore_list_file_path = config.get("IgnoreList", "ignore_list_file_path", fallback=DEFAULT_SETTINGS['IgnoreList']['ignore_list_file_path'])
    ignore_list = load_ignore_list(ignore_list_file_path)

    # Initialize Mod Manager
    mod_manager = ModManager(mods_dir=mods_folder_path, factorio_version="2.0", no_backup=args.no_bcp)
    
    try:
        local_mods = mod_manager.scan_local_mods()
        print(f"Located {len(local_mods)} installed mods in directory: {mods_folder_path}")
    except Exception as err:
        logger.error(f"Error loading installed mods: {err}")
        return

    # Filter ignored mods
    mods_to_check = [mod for mod in local_mods if mod.name not in ignore_list and mod.is_installed]
    
    if not mods_to_check:
        print("No mods to check for updates.")
        return

    # Check for available updates
    print("Checking for updates...")
    available_updates = []
    
    for mod in mods_to_check:
        if mod_manager.fetch_remote_data(mod.name):
            latest_release = mod.get_latest_remote_release()
            if latest_release and is_newer(latest_release.version, mod.local_data.version):
                available_updates.append((mod, latest_release))
                print(f"Update available: '{mod.name}' {mod.local_data.version} -> {latest_release.version}")

    if not available_updates:
        print("No updates found.")
        return

    print(f"Found {len(available_updates)} mods with available updates.")

    if not args.yes:
        wait_for_user_confirmation("If you wish to update the ignore list, edit the file and press Enter to continue.")
        ignore_list = load_ignore_list(ignore_list_file_path)

    # Start download
    for mod, release in available_updates:
        if mod.name in ignore_list:
            continue
        try:
            print(f"Downloading {mod.name} v{release.version}...")
            mod_manager.install_release(mod.name, release)
        except Exception as e:
            logger.error(f"Failed to update {mod.name}: {e}")

    print("Update process finished.")

if __name__ == '__main__':
    main()
