from dataclasses import dataclass
from enum import Enum
from typing import Set, Dict, Iterable

@dataclass
class UserReadableEntities:
    readable_projects: Set[str]
    readable_phases: Set[str]
    readable_tasks: Set[str]

    def to_dict(self) -> Dict[str, Iterable[str]]:
        return {
            "projects": sorted(self.readable_projects),
            "phases": sorted(self.readable_phases),
            "tasks": sorted(self.readable_tasks),
        }