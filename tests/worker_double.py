"""Subprocess fixture for launch, recording and shutdown. Does not import Kit."""

import json
import os
import time

from robobench import worker
from robobench.scenes import layout


class SoftwareOnly:
    def __init__(self, cfg, trace):
        assert cfg["headless"] and "OPENAI_API_KEY" not in os.environ
        self.trace = trace
        self.objects = layout(cfg["scene"], cfg["seed"])
        self.clock = 0.0

    def is_running(self):
        return True

    def step(self):
        time.sleep(0.002)
        self.clock += 0.05
        self.trace.sample(self)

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
    worker.create = SoftwareOnly
    worker.run(json.loads(os.environ["ROBOBENCH_SETTINGS"]))
