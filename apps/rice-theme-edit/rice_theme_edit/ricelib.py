"""Put the repo's lib/ on sys.path and configure the engine for the live
machine (default paths: ~/.config/rice-themes, OUT=$HOME)."""
import os
import sys


def _find_lib():
    d = os.path.dirname(os.path.realpath(__file__))
    for _ in range(6):
        if os.path.isdir(os.path.join(d, "lib", "rice")):
            return os.path.join(d, "lib")
        d = os.path.dirname(d)
    return None


_lib = os.environ.get("RICE_LIB") or _find_lib()
if _lib and _lib not in sys.path:
    sys.path.insert(0, _lib)

import rice  # noqa: E402,F401
from rice import env, themes, apply, color, extract  # noqa: E402,F401

env.configure()
