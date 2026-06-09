from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Optional

from models.game_mod import GameMod
from utils.version_comparator import is_newer
from web_api.factorio_web_api import FactorioAPIClient
from utils.singleton_console import ConsoleSingleton

console = ConsoleSingleton()


class ModSynchronizer:
    """Synchronizes locally installed mods with the Factorio mod portal."""

    def __init__(self, api_client: FactorioAPIClient):
        """
        Args:
            api_client (FactorioAPIClient): Client for retrieving mod data from the portal.
        """
        self.api_client = api_client

    @staticmethod
    def find_new_releases_from_remote(local_mod: GameMod, remote_mod: GameMod) -> Optional[GameMod]:
        """
        Compares local mod version with remote releases using SemVer.
        Returns the remote_mod containing only releases newer than the local version.

        Args:
            local_mod (GameMod): Locally installed mod.
            remote_mod (GameMod): Mod data from the portal containing available releases.

        Returns:
            Optional[GameMod]: Remote mod with filtered new releases, or None if no updates are available.
        """
        if not local_mod.releases:
            console.warning(
                f"No local .zip files found for mod '{local_mod.name}'. "
                f"It is listed in mod-list.json but has no corresponding archive. Skipping."
            )
            return None

        local_version = local_mod.get_latest_release().version

        remote_mod.releases = [
            release for release in remote_mod.releases
            if is_newer(release.version, local_version)
        ]

        return remote_mod if remote_mod.releases else None

    def find_updates_of_mods_list(self, local_mods: List[GameMod]) -> List[GameMod]:
        """
        Checks a list of local mods for available updates on the portal.
        Uses a thread pool for concurrent API requests.

        Args:
            local_mods (List[GameMod]): List of locally installed mods.

        Returns:
            List[GameMod]: List of mods that have updates available.
        """
        updated_mods = []

        with ThreadPoolExecutor() as executor:
            future_to_mod = {
                executor.submit(self.api_client.get_mod_details, mod): mod
                for mod in local_mods
            }

            for future in as_completed(future_to_mod):
                local_mod = future_to_mod[future]
                try:
                    remote_mod = future.result()
                    if remote_mod:
                        updated_mod = self.find_new_releases_from_remote(local_mod, remote_mod)
                        if updated_mod:
                            updated_mods.append(updated_mod)
                            latest = updated_mod.get_latest_release()
                            local_ver = local_mod.get_latest_release().version
                            console.success(
                                f"Update available: '{local_mod.name}' "
                                f"{local_ver} -> {latest.version} "
                                f"(Factorio {latest.info_json.factorio_version})"
                            )
                except Exception as e:
                    console.error(f"Error syncing mod '{local_mod.name}': {e}")

        return updated_mods