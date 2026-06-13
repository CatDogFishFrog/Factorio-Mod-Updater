from typing import List, Dict, Tuple
from factorio_mod_manager.models.mod_data import ModData
from factorio_mod_manager.models.dependency import Dependency
from factorio_mod_manager.logger import logger, time_it
from factorio_mod_manager.utils import parse_version

class DependencyResolver:
    def __init__(self, factorio_version: str):
        self.factorio_version = factorio_version

    def _check_version(self, installed_version: str, operator: str, required_version: str) -> bool:
        v1 = parse_version(installed_version)
        v2 = parse_version(required_version)
        if operator == ">=": return v1 >= v2
        if operator == "<=": return v1 <= v2
        if operator == ">": return v1 > v2
        if operator == "<": return v1 < v2
        if operator == "=": return v1 == v2
        return True

    @time_it
    def check_dependencies(self, mod: ModData, all_mods: Dict[str, ModData]) -> Tuple[List[Dependency], List[str]]:
        """
        Checks if the mod's dependencies are satisfied.
        Returns:
            Tuple[missing_dependencies: List[Dependency], conflicts: List[str]]
        """
        missing = []
        conflicts = []

        if not mod.local_data:
            logger.debug(f"Mod {mod.name} has no local data. Skipping dependency check.")
            return missing, conflicts

        logger.trace(f"Checking dependencies for {mod.name}")
        # Check factorio version
        if mod.local_data.factorio_version != self.factorio_version:
            # Note: factorio allows 0.18 for 1.0, but usually we just check strict equality or handle exceptions later.
            msg = f"Incompatible factorio version. Required: {mod.local_data.factorio_version}, Current: {self.factorio_version}"
            conflicts.append(msg)
            logger.trace(f"Dependency conflict: {msg}")

        for dep in mod.local_data.dependencies:
            if dep.name == "base":
                # Assuming base is always present and matches factorio_version implicitly.
                continue

            target_mod = all_mods.get(dep.name)
            is_active = target_mod is not None and target_mod.is_installed and target_mod.is_enabled

            if dep.is_incompatible:
                if is_active:
                    msg = f"Incompatible mod '{dep.name}' is installed and enabled."
                    conflicts.append(msg)
                    logger.trace(f"Dependency conflict: {msg}")
            elif dep.is_hard_requirement or dep.prefix == "~":
                if not is_active:
                    missing.append(dep)
                    logger.trace(f"Missing dependency: {dep.name}")
                elif dep.operator and dep.version:
                    if not self._check_version(target_mod.local_data.version, dep.operator, dep.version):
                        missing.append(dep)
                        logger.trace(f"Version mismatch for {dep.name}: {target_mod.local_data.version} does not satisfy {dep.operator} {dep.version}")
            elif dep.is_optional:
                if is_active and dep.operator and dep.version:
                    if not self._check_version(target_mod.local_data.version, dep.operator, dep.version):
                        msg = f"Optional mod '{dep.name}' is installed but version {target_mod.local_data.version} does not satisfy {dep.operator} {dep.version}."
                        conflicts.append(msg)
                        logger.trace(f"Dependency conflict: {msg}")

        if missing or conflicts:
            logger.debug(f"Dependencies check for {mod.name} resulted in {len(missing)} missing and {len(conflicts)} conflicts.")
        else:
            logger.trace(f"All dependencies satisfied for {mod.name}")
            
        return missing, conflicts
