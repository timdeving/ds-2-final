"""Manager base classes (same pattern as in the humo base_api).

A manager is a singleton: every subclass has exactly one shared instance.
We use it to load the map once and share it between all API requests.
"""

__all__ = ("BaseManager", "ManagerNotReady")


class ManagerNotReady(Exception):
    pass


class BaseManager:
    _manager_instance = None

    def __new__(cls, *args, **kwargs):
        instance = getattr(cls, "_manager_instance", None)
        if instance is None:
            instance = cls._manager_instance = super().__new__(cls)
        return instance

    @classmethod
    def get_current_manager(cls):
        manager = cls._manager_instance
        if not manager:
            raise ManagerNotReady("Manager is not ready yet")
        return manager
