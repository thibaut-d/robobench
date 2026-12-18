"""Native MuJoCo engine."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .simulation import Simulator

__all__ = ["Simulator"]


def __getattr__(name: str) -> type["Simulator"]:
    # Asset preparation and the supervisor need neither a GPU nor an OpenGL import.
    if name == "Simulator":
        from .simulation import Simulator

        return Simulator
    raise AttributeError(name)
