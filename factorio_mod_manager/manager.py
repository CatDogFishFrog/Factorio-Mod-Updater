import os
import zipfile
import json
from typing import List, Dict, Optional

from factorio_mod_manager.models.mod_data import ModData, ModLocalData, Release
from factorio_mod_manager.models.dependency import Dependency
from factorio_mod_manager.scanner.local_scanner import LocalScanner
from factorio_mod_manager.api.portal_client import PortalClient
from factorio_mod_manager.api.downloader import ModDownloader
from factorio_mod_manager.core.dependency_resolver import DependencyResolver
from factorio_mod_manager.logger import logger, time_it

BUILT_IN_MODS = {"base", "core", "elevated-rails", "quality", "space-age"}

class ModManager:
    def __init__(self, mods_dir: str, factorio_version: str = "2.0", no_backup: bool = False):
        self.mods_dir = mods_dir
        self.scanner = LocalScanner(mods_dir)
        self.portal = PortalClient()
        self.downloader = ModDownloader(mods_dir, no_backup=no_backup)
        self.resolver = DependencyResolver(factorio_version)
        self._mods: Dict[str, ModData] = {}
        logger.info(f"ModManager initialized with mods_dir='{mods_dir}', factorio_version='{factorio_version}', no_backup={no_backup}")

    @time_it
    def scan_local_mods(self) -> List[ModData]:
        logger.debug("Starting local mods scan...")
        mods_list = self.scanner.scan_local_mods()
        self._mods = {mod.name: mod for mod in mods_list}
        logger.info(f"ModManager loaded {len(self._mods)} mods into state.")
        return mods_list

    def get_mod(self, mod_name: str) -> Optional[ModData]:
        return self._mods.get(mod_name)

    @time_it
    def fetch_remote_data(self, mod_name: str) -> bool:
        mod = self.get_mod(mod_name)
        if not mod:
            logger.warning(f"Cannot fetch remote data: mod '{mod_name}' not found in state.")
            return False
        remote_data = self.portal.fetch_remote_data(mod_name)
        if remote_data:
            mod.remote_data = remote_data
            logger.debug(f"Remote data attached to mod '{mod_name}'.")
            return True
        logger.warning(f"Failed to fetch remote data for mod '{mod_name}'.")
        return False

    @time_it
    def fetch_all_remote_data(self):
        logger.info("Fetching remote data for all loaded mods...")
        self.portal.fetch_for_mods(list(self._mods.values()))

    def _save_mod_list_state(self):
        mod_list = {name: mod.is_enabled for name, mod in self._mods.items()}
        self.scanner.save_mod_list(mod_list)
        logger.trace("Saved mod-list.json state.")

    def enable_mod(self, mod_name: str) -> bool:
        if mod_name not in self._mods and mod_name in BUILT_IN_MODS:
            self._mods[mod_name] = ModData(name=mod_name)
        
        mod = self.get_mod(mod_name)
        if mod and (mod.is_installed or mod.name in BUILT_IN_MODS):
            mod.is_enabled = True
            self._save_mod_list_state()
            logger.info(f"Enabled mod '{mod_name}'.")
            return True
        logger.warning(f"Cannot enable mod '{mod_name}': not found or not installed.")
        return False

    def disable_mod(self, mod_name: str) -> bool:
        if mod_name not in self._mods and mod_name in BUILT_IN_MODS:
            self._mods[mod_name] = ModData(name=mod_name)
            
        mod = self.get_mod(mod_name)
        if mod:
            mod.is_enabled = False
            self._save_mod_list_state()
            logger.info(f"Disabled mod '{mod_name}'.")
            return True
        logger.warning(f"Cannot disable mod '{mod_name}': not found.")
        return False

    def delete_mod(self, mod_name: str) -> bool:
        """Fully removes mod: deletes archive, removes from internal state and mod-list.json."""
        mod = self.get_mod(mod_name)
        if mod and mod.is_installed:
            try:
                os.remove(mod.local_data.archive_path)
            except Exception as e:
                logger.error(f"Failed to delete archive for '{mod_name}': {e}")
                return False
        
        if mod_name in self._mods:
            del self._mods[mod_name]
            self._save_mod_list_state()
            logger.info(f"Deleted mod '{mod_name}' from state and mod-list.json.")
            return True
        
        logger.warning(f"Cannot delete mod '{mod_name}': not found in state.")
        return False

    def _build_local_data_from_archive(self, archive_path: str) -> Optional[ModLocalData]:
        """Reads a mod zip archive and builds ModLocalData without a full rescan."""
        try:
            stat = os.stat(archive_path)
            info_json = {}
            with zipfile.ZipFile(archive_path) as zf:
                for file_info in zf.infolist():
                    if file_info.filename.endswith('info.json') and '/' in file_info.filename:
                        parts = file_info.filename.split('/')
                        if len(parts) == 2 and parts[1] == 'info.json':
                            with zf.open(file_info) as f:
                                info_json = json.load(f)
                            break
            
            deps_strings = info_json.get('dependencies', ['base'])
            deps = [Dependency.from_string(d) for d in deps_strings]
            
            return ModLocalData(
                archive_path=archive_path,
                version=info_json.get('version', '0.0.0'),
                file_size_bytes=stat.st_size,
                modified_at=stat.st_mtime,
                dependencies=deps,
                factorio_version=info_json.get('factorio_version', '0.12')
            )
        except Exception as e:
            logger.error(f"Failed to read archive {archive_path}: {e}")
            return None

    @time_it
    def install_release(self, mod_name: str, release: Release, progress_callback=None) -> str:
        """Downloads and installs a specific release. Updates local_data in-place."""
        logger.info(f"Installing release {release.version} for '{mod_name}'...")
        path = self.downloader.download_release(mod_name, release, progress_callback)
        
        if mod_name not in self._mods:
            self._mods[mod_name] = ModData(name=mod_name)
            logger.debug(f"Added new mod '{mod_name}' to state after installation.")
        
        mod = self._mods[mod_name]
        mod.is_enabled = True
        mod.local_data = self._build_local_data_from_archive(path)
        self._save_mod_list_state()
        
        logger.success(f"Successfully installed and enabled '{mod_name}' v{release.version}.")
        return path

    def get_release_by_version(self, mod_name: str, version: str) -> Optional[Release]:
        """Finds a specific release by version string from remote data."""
        mod = self.get_mod(mod_name)
        if mod and mod.remote_data:
            for release in mod.remote_data.releases:
                if release.version == version:
                    return release
        return None

    def check_dependencies(self, mod_name: str) -> dict:
        """Returns missing dependencies and conflicts for a given mod."""
        mod = self.get_mod(mod_name)
        if not mod:
            logger.warning(f"Cannot check dependencies: mod '{mod_name}' not found locally.")
            return {"missing": [], "conflicts": [f"Mod {mod_name} not found locally."]}
            
        missing, conflicts = self.resolver.check_dependencies(mod, self._mods)
        return {"missing": missing, "conflicts": conflicts}

    @time_it
    def download_and_install_dependencies(self, mod_name: str):
        """Recursively checks missing dependencies, fetches their remote data, and installs the latest valid releases."""
        logger.info(f"Resolving and installing dependencies for '{mod_name}'...")
        # This is a basic implementation of recursive dependency fetching
        # In a full robust system, we would resolve a full dependency graph before downloading.
        checked = set()
        
        def resolve_recursively(name: str):
            if name in checked:
                return
            checked.add(name)
            
            deps_status = self.check_dependencies(name)
            for missing_dep in deps_status["missing"]:
                missing_name = missing_dep.name
                
                # Fetch remote if not present locally
                if missing_name not in self._mods or not self._mods[missing_name].remote_data:
                    logger.debug(f"Fetching remote data for missing dependency '{missing_name}'...")
                    if missing_name not in self._mods:
                        self._mods[missing_name] = ModData(name=missing_name)
                    self.fetch_remote_data(missing_name)
                
                missing_mod = self._mods.get(missing_name)
                if missing_mod and missing_mod.remote_data:
                    latest = missing_mod.get_latest_remote_release()
                    if latest:
                        # For a production system, verify `latest` version matches `missing_dep` requirements
                        logger.info(f"Installing missing dependency '{missing_name}' v{latest.version}")
                        self.install_release(missing_name, latest)
                        resolve_recursively(missing_name)
                    else:
                        logger.error(f"No valid release found for dependency '{missing_name}'.")
                else:
                    logger.error(f"Could not fetch remote data for dependency '{missing_name}'.")

        resolve_recursively(mod_name)
        logger.success(f"Dependency resolution complete for '{mod_name}'.")
