"""Keeps the single, already-loaded Navigator in memory.

Loading the map and building the graph takes under a second,
so it happens once (when the server starts), not on every request.
"""

from ..core import settings
from ..services import Navigator
from .base import BaseManager

__all__ = ("NavigatorManager",)


class NavigatorManager(BaseManager):

    def __init__(self) -> None:
        self.navigator = Navigator.from_file(
            settings.MAP_FILE, settings.MAX_SNAP_DISTANCE_M
        )

    @classmethod
    def get_current_manager(cls):
        if not cls._manager_instance:
            cls._manager_instance = cls()
        return super().get_current_manager()

    @classmethod
    def get_current_instance(cls) -> Navigator:
        return cls.get_current_manager().navigator
