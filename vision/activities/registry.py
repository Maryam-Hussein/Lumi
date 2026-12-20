"""Configurable behavior by activity nature; catalog content always comes from SQLite."""

from dataclasses import dataclass
from typing import Any

from vision.catalog_repo import CatalogRepository


@dataclass(frozen=True)
class NatureModule:
    nature: str
    default_pace: str
    pace_choices: tuple[str, ...]
    selectable: tuple[str, ...]

    def options(self, activity: dict[str, Any], repo: CatalogRepository) -> dict[str, Any]:
        return {
            "nature": self.nature,
            "default_pace": activity["default_pace"],
            "pace_choices": list(self.pace_choices),
            "selectable": {key: repo.list_selectable(key, activity["activity_code"]) for key in self.selectable},
        }


class ActivityRegistry:
    def __init__(self, modules: dict[str, NatureModule]) -> None:
        self._modules = dict(modules)

    def options_for(self, activity: dict[str, Any], repo: CatalogRepository) -> dict[str, Any]:
        nature = activity["activity_nature"]
        module = self._modules.get(nature, NatureModule(nature, activity["default_pace"], ("SLOW", "NORMAL", "FAST"), ("stories", "characters")))
        return module.options(activity, repo)


def build_registry() -> ActivityRegistry:
    definitions = {
        "SENSORY_REG": ("SLOW", ("SLOW", "NORMAL"), ("stories", "characters")),
        "SOCIAL_COMM": ("NORMAL", ("SLOW", "NORMAL"), ("stories", "characters")),
        "FINE_MOTOR": ("SLOW", ("SLOW", "NORMAL", "FAST"), ("stories", "characters")),
        "COGNITIVE_FLEX": ("NORMAL", ("SLOW", "NORMAL", "FAST"), ("stories", "characters")),
    }
    return ActivityRegistry({key: NatureModule(key, pace, choices, selectable) for key, (pace, choices, selectable) in definitions.items()})
