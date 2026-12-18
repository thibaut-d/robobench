"""Subprocess fixture for launch, recording and shutdown. Does not import Kit."""

import json
import os
import time
from types import SimpleNamespace

from robobench import worker
from robobench.scenes import layout


class SoftwareOnly(worker.Traced):
    def __init__(self, scene, seed, headless):
        assert headless and "OPENAI_API_KEY" not in os.environ
        self.app = SimpleNamespace(is_running=lambda: True)
        self.objects = layout(scene, seed)
        self.clock = 0.0

    def step(self):
        time.sleep(0.002)
        self.clock += 0.05
        self.sample()

    def snapshot(self):
        return dict(time=self.clock, objects=self.objects, robot=[0, 0, 0], collisions=None)

    def execute(self, name, args, cancelled):
        if name == "observe":
            return {"image": "cGl4ZWw="}
        assert name == "stop"
        return {}

    def close(self):
        pass


if __name__ == "__main__":
    worker.Traced = SoftwareOnly
    worker.run(json.loads(os.environ["ROBOBENCH_SETTINGS"]))
