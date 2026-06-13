import os
import random
import re
import shutil
import requests
from requests.exceptions import HTTPError, ConnectionError, Timeout
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Optional

from factorio_mod_manager.models.mod_data import ModData, Release
from factorio_mod_manager.exceptions import DownloadError, EmptyFileError
from factorio_mod_manager.logger import logger, time_it
from factorio_mod_manager.utils import calculate_sha1


class ModDownloader:
    def __init__(self, download_dir: str, no_backup: bool = False):
        self.download_dir = download_dir
        self.no_backup = no_backup
        os.makedirs(download_dir, exist_ok=True)

    def _generate_download_link(self, name: str, version: str) -> str:
        anticache = random.randint(1, 1_000_000_000)
        return f"https://mods-storage.re146.dev/{name}/{version}.zip?anticache={anticache}"

    def _handle_old_versions(self, mod_name: str, new_version: str):
        pattern = re.compile(rf"{re.escape(mod_name)}_\d+\.\d+\.\d+\.zip")
        old_files = [
            f for f in os.listdir(self.download_dir) 
            if pattern.match(f) and f != f"{mod_name}_{new_version}.zip"
        ]

        if not old_files:
            return

        if self.no_backup:
            for f in old_files:
                try:
                    os.remove(os.path.join(self.download_dir, f))
                except Exception:
                    pass
        else:
            backup_dir = os.path.join(os.path.dirname(self.download_dir), "backup_old_mods")
            os.makedirs(backup_dir, exist_ok=True)
            for f in old_files:
                src = os.path.join(self.download_dir, f)
                dst = os.path.join(backup_dir, f)
                try:
                    shutil.move(src, dst)
                    logger.debug(f"Moved old version '{f}' to backup.")
                except Exception as e:
                    logger.error(f"Failed to move '{f}' to backup: {e}")

    @time_it
    def download_release(self, mod_name: str, release: Release, progress_callback=None) -> str:
        logger.info(f"Starting download for {mod_name} version {release.version}")
        download_link = self._generate_download_link(mod_name, release.version)
        logger.debug(f"Generated download link: {download_link}")
        file_path = os.path.join(self.download_dir, f"{mod_name}_{release.version}.zip")

        try:
            return self._download_with_retry(download_link, file_path, mod_name, release, progress_callback)
        except DownloadError:
            raise

    def _download_with_retry(self, download_link: str, file_path: str, mod_name: str, release: Release, progress_callback=None) -> str:
        try:
            return self._download_from_url(download_link, file_path, mod_name, release, progress_callback)
        except DownloadError as e:
            logger.warning(f"First download attempt failed for {release.version}: {e}. Retrying...")
            return self._download_from_url(download_link, file_path, mod_name, release, progress_callback)

    def _download_from_url(self, download_link: str, file_path: str, mod_name: str, release: Release, progress_callback=None) -> str:
        try:
            response = requests.get(download_link, stream=True, timeout=10)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            bytes_downloaded = 0
            
            with open(file_path, 'wb') as file:
                for chunk in response.iter_content(chunk_size=8192):
                    file.write(chunk)
                    bytes_downloaded += len(chunk)
                    if progress_callback:
                        progress_callback(bytes_downloaded, total_size)
            
            logger.trace(f"Downloaded {bytes_downloaded} bytes for {mod_name}")

            if os.path.getsize(file_path) == 0:
                logger.error(f"Downloaded file {file_path} is empty.")
                raise EmptyFileError("Downloaded file is empty.")

            downloaded_sha1 = calculate_sha1(file_path)
            logger.trace(f"Calculated SHA1: {downloaded_sha1}, Expected: {release.sha1}")
            if downloaded_sha1 != release.sha1:
                logger.error(f"SHA1 mismatch for {mod_name} v{release.version}. Expected: {release.sha1}, Got: {downloaded_sha1}")
                raise DownloadError(f"SHA-1 hash mismatch for {release.version}")

            self._handle_old_versions(mod_name, release.version)
            logger.debug(f"Successfully downloaded {mod_name} to {file_path}")
            return file_path
        except (HTTPError, ConnectionError, Timeout) as e:
            logger.error(f"Network error during download of {mod_name}: {e}")
            raise DownloadError(f"Network error during download: {e}")
