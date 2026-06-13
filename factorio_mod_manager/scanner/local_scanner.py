import json
import os
import re
import zipfile
from typing import Dict, List, Optional

from factorio_mod_manager.models.dependency import Dependency
from factorio_mod_manager.models.mod_data import ModData, ModLocalData
from factorio_mod_manager.exceptions import ModProcessingError
from factorio_mod_manager.logger import logger, time_it
from factorio_mod_manager.utils import is_newer


class LocalScanner:
    def __init__(self, mods_dir: str):
        self.mods_dir = mods_dir
        self.mod_list_path = os.path.join(mods_dir, "mod-list.json")

    @time_it
    def read_mod_list(self) -> Dict[str, bool]:
        if not os.path.exists(self.mod_list_path):
            logger.warning(f"mod-list.json not found at {self.mod_list_path}")
            return {}
        try:
            with open(self.mod_list_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            mods_state = {mod['name']: mod['enabled'] for mod in data.get('mods', [])}
            logger.debug(f"Read {len(mods_state)} mod states from mod-list.json")
            return mods_state
        except Exception as e:
            logger.error(f"Failed to read mod-list.json: {e}")
            raise ModProcessingError(f"Failed to read mod-list.json: {e}")

    @time_it
    def save_mod_list(self, mod_list: Dict[str, bool]) -> None:
        mods = [{"name": name, "enabled": enabled} for name, enabled in mod_list.items()]
        try:
            with open(self.mod_list_path, 'w', encoding='utf-8') as f:
                json.dump({"mods": mods}, f, indent=2)
            logger.debug(f"Saved {len(mods)} mod states to mod-list.json")
        except Exception as e:
            logger.error(f"Failed to save mod-list.json: {e}")
            raise ModProcessingError(f"Failed to save mod-list.json: {e}")

    def _read_info_json_from_zip(self, zip_path: str) -> dict:
        try:
            with zipfile.ZipFile(zip_path) as zf:
                for file_info in zf.infolist():
                    if file_info.filename.endswith('info.json') and '/' in file_info.filename:
                        # factorio mod zips usually have {mod_name}_{version}/info.json
                        parts = file_info.filename.split('/')
                        if len(parts) == 2 and parts[1] == 'info.json':
                            with zf.open(file_info) as f:
                                logger.trace(f"Read info.json from {zip_path}")
                                return json.load(f)
        except Exception as e:
            logger.debug(f"Failed to read info.json from {zip_path}: {e}")
        return {}

    @time_it
    def scan_local_mods(self) -> List[ModData]:
        logger.info(f"Scanning local mods in {self.mods_dir}")
        mod_list_states = self.read_mod_list()
        
        found_archives = {}
        pattern = re.compile(r"^(.+)_(\d+\.\d+\.\d+)\.zip$")
        
        if os.path.exists(self.mods_dir):
            for file_name in os.listdir(self.mods_dir):
                match = pattern.match(file_name)
                if match:
                    name = match.group(1)
                    version = match.group(2)
                    archive_path = os.path.join(self.mods_dir, file_name)
                    
                    # We might have multiple versions of the same mod locally.
                    # We usually care about the latest one or all of them. Let's just take the last parsed or highest version.
                    # For simplicity, we just keep the newest one we find.

                    if name in found_archives:
                        if not is_newer(version, found_archives[name]['version']):
                            continue
                    
                    logger.trace(f"Found local mod archive: {name} v{version}")
                    stat = os.stat(archive_path)
                    info_json = self._read_info_json_from_zip(archive_path)
                    
                    deps_strings = info_json.get('dependencies', ["base"])
                    deps = [Dependency.from_string(d) for d in deps_strings]
                    
                    found_archives[name] = {
                        'archive_path': archive_path,
                        'version': version,
                        'file_size_bytes': stat.st_size,
                        'modified_at': stat.st_mtime,
                        'dependencies': deps,
                        'factorio_version': info_json.get('factorio_version', '0.12')
                    }

        result = []
        # Add all mods from mod-list.json
        for name, enabled in mod_list_states.items():
            mod_data = ModData(name=name, is_enabled=enabled)
            if name in found_archives:
                data = found_archives.pop(name)
                mod_data.local_data = ModLocalData(**data)
            result.append(mod_data)
            
        # Add local archives that are not in mod-list.json (implicitly disabled)
        for name, data in found_archives.items():
            mod_data = ModData(name=name, is_enabled=False)
            mod_data.local_data = ModLocalData(**data)
            result.append(mod_data)
            
        logger.info(f"Scan complete. Found {len(result)} total mods (enabled and disabled).")
        return result
