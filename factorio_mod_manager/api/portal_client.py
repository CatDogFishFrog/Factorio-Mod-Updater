import json
import requests
from typing import List, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

from factorio_mod_manager.models.mod_data import ModData, ModRemoteData
from factorio_mod_manager.exceptions import ModProcessingError
from factorio_mod_manager.logger import logger, time_it

class PortalClient:
    BASE_URL = "https://mods.factorio.com/api/mods/"

    @time_it
    def fetch_remote_data(self, mod_name: str) -> Optional[ModRemoteData]:
        url = f"{self.BASE_URL}{mod_name}/full"
        logger.debug(f"Fetching remote data for {mod_name} from {url}")
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            logger.trace(f"Successfully fetched API JSON for {mod_name}")
            return ModRemoteData.from_api_json(response.json())
        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP error fetching {mod_name}: {e}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error fetching {mod_name}: {e}")
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error for {mod_name}: {e}")
        return None

    @time_it
    def fetch_for_mods(self, mods: List[ModData]) -> None:
        """Fetches remote data for multiple mods concurrently and updates them in-place."""
        logger.info(f"Fetching remote data for {len(mods)} mods concurrently")
        with ThreadPoolExecutor() as executor:
            future_to_mod = {executor.submit(self.fetch_remote_data, mod.name): mod for mod in mods}
            for future in as_completed(future_to_mod):
                mod = future_to_mod[future]
                try:
                    remote_data = future.result()
                    if remote_data:
                        mod.remote_data = remote_data
                except Exception as e:
                    logger.error(f"Concurrent fetch failed for {mod.name}: {e}")
