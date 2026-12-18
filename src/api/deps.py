"""FastAPI dependencies: objects that route handlers receive as arguments."""

from typing import Annotated

from fastapi import Depends

from ..managers import NavigatorManager
from ..services import Navigator

__all__ = ("get_navigator", "NavigatorDep")


def get_navigator() -> Navigator:
    return NavigatorManager.get_current_instance()


NavigatorDep = Annotated[Navigator, Depends(get_navigator)]
