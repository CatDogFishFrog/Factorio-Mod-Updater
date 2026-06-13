import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class Dependency:
    name: str
    prefix: str = ""
    operator: Optional[str] = None
    version: Optional[str] = None

    @classmethod
    def from_string(cls, dep_string: str) -> 'Dependency':
        dep_string = dep_string.strip()
        
        prefix = ""
        for p in ["!", "(?)", "?", "~"]:
            if dep_string.startswith(p):
                prefix = p
                dep_string = dep_string[len(p):].strip()
                break

        # Match name, operator, and version (e.g., "mod-name >= 1.2.3")
        match = re.match(r"^([a-zA-Z0-9_\-]+)(?:\s*(>=|<=|>|<|=)\s*([0-9\.]+))?$", dep_string)
        if not match:
            # Fallback if no operator/version
            return cls(name=dep_string, prefix=prefix)
            
        name = match.group(1)
        operator = match.group(2)
        version = match.group(3)
        return cls(name=name, prefix=prefix, operator=operator, version=version)

    @property
    def is_incompatible(self) -> bool:
        return self.prefix == "!"

    @property
    def is_optional(self) -> bool:
        return self.prefix in ["?", "(?)"]

    @property
    def is_hard_requirement(self) -> bool:
        return self.prefix == ""

    def __str__(self) -> str:
        res = f"{self.prefix} " if self.prefix else ""
        res += self.name
        if self.operator and self.version:
            res += f" {self.operator} {self.version}"
        return res.strip()
