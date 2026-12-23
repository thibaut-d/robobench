"""The five physical stations are unchanged since v4.2."""

from robobench.v42.cells import Rig as Standard


class Rig(Standard):
    def __init__(self, number: int, seed: int = 42, *, version: str = "v4.3"):
        super().__init__(number, seed, version="v4.2" if version == "v4.3" else version)
