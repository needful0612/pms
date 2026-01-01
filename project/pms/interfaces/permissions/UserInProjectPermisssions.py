from dataclasses import dataclass
from enum import Enum
from typing import Set, Dict, Iterable

@dataclass
class UserInProjectPermissions:
    perms: Set[str]