from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

from factorio_mod_manager.models.changelog import ChangelogEntry
from factorio_mod_manager.models.dependency import Dependency
from factorio_mod_manager.utils import parse_datetime, parse_version


@dataclass
class ReleaseInfoJson:
    dependencies: List[Dependency]
    factorio_version: str


@dataclass
class Release:
    download_url: Optional[str] = None
    file_name: str = ""
    info_json: Optional[ReleaseInfoJson] = None
    released_at: Optional[datetime] = None
    sha1: str = ""
    version: str = ""


@dataclass
class ModRemoteData:
    category: Optional[str] = None
    changelog: List[ChangelogEntry] = field(default_factory=list)
    created_at: Optional[datetime] = None
    description: Optional[str] = None
    downloads_count: Optional[int] = None
    homepage: Optional[str] = None
    last_highlighted_at: Optional[datetime] = None
    owner: Optional[str] = None
    releases: List[Release] = field(default_factory=list)
    score: Optional[float] = None
    summary: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    title: Optional[str] = None
    updated_at: Optional[datetime] = None
    thumbnail: Optional[str] = None

    @staticmethod
    def from_api_json(data: dict) -> 'ModRemoteData':
        releases = []
        for release_data in data.get('releases', []):
            info = release_data.get('info_json', {})
            deps = [Dependency.from_string(d) for d in info.get('dependencies', ["base"])]
            info_json_obj = ReleaseInfoJson(
                dependencies=deps,
                factorio_version=info.get('factorio_version', '0.12')
            )
            releases.append(Release(
                download_url=release_data.get('download_url'),
                file_name=release_data.get('file_name', ''),
                info_json=info_json_obj,
                released_at=parse_datetime(release_data.get('released_at')),
                sha1=release_data.get('sha1', ''),
                version=release_data.get('version', '')
            ))

        return ModRemoteData(
            category=data.get('category'),
            changelog=ChangelogEntry.from_changelog_file(data.get('changelog', '')),
            created_at=parse_datetime(data.get('created_at')),
            description=data.get('description'),
            downloads_count=data.get('downloads_count'),
            homepage=data.get('homepage'),
            last_highlighted_at=parse_datetime(data.get('last_highlighted_at')),
            owner=data.get('owner'),
            releases=releases,
            score=data.get('score'),
            summary=data.get('summary'),
            tags=data.get('tags', []),
            title=data.get('title'),
            updated_at=parse_datetime(data.get('updated_at')),
            thumbnail=data.get('thumbnail')
        )

    def get_latest_release(self) -> Optional[Release]:
        if not self.releases:
            return None
        return max(self.releases, key=lambda r: parse_version(r.version))


@dataclass
class ModLocalData:
    archive_path: str
    version: str
    file_size_bytes: int
    modified_at: float
    dependencies: List[Dependency]
    factorio_version: str


@dataclass
class ModData:
    name: str
    is_enabled: bool = False
    local_data: Optional[ModLocalData] = None
    remote_data: Optional[ModRemoteData] = None

    @property
    def is_installed(self) -> bool:
        return self.local_data is not None

    def get_latest_remote_release(self) -> Optional[Release]:
        if not self.remote_data:
            return None
        return self.remote_data.get_latest_release()
