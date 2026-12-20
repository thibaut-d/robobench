"""Public photo and mission text. No simulator or provider is started here."""

import base64
from pathlib import Path

from robobench.agent import Model
from robobench.api import Data
from robobench.providers import Reply

from . import PROMPT


def briefing() -> Data:
    png = Path(__file__).with_name("reference.png").read_bytes()
    return dict(role="user", content=PROMPT, image=base64.b64encode(png).decode("ascii"))


class PhotoModel:
    """Keep the target and the first mast capture separate in the existing model contract."""

    def __init__(self, model: Model):
        self.model = model
        self.target = briefing()

    def complete(self, messages: list[Data], tools: list[Data], *, timeout: float) -> Reply:
        system, first, *tail = messages
        if first.get("content") != PROMPT or not first.get("image"):
            raise ValueError("La consigne et la vue du mât sont requises")
        mast = {**first, "content": "Caméra du mât au départ"}
        return self.model.complete(
            [system, self.target.copy(), mast, *tail], tools, timeout=timeout
        )
