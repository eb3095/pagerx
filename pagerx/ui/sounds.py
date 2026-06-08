"""Discovery sound helper."""

from __future__ import annotations

import os
import subprocess
import sys

DISCOVERY_SOUNDS = (
    "/System/Library/Sounds/Ping.aiff",
    "/System/Library/Sounds/Glass.aiff",
)


class DiscoverySound:
    @staticmethod
    def play() -> None:
        for sound in DISCOVERY_SOUNDS:
            if os.path.isfile(sound):
                subprocess.Popen(
                    ["afplay", sound],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return
        sys.stdout.write("\a")
        sys.stdout.flush()
