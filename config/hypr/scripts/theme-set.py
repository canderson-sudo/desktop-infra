#!/usr/bin/env python3
"""Thin shim over the rice package. All logic lives in ~/Projects/rice/lib/rice/.
This file stays at its historical path so theme-picker.py and old muscle
memory keep working; it just locates lib/ and hands off to rice.cli.main.
"""
import os
import sys

_d = os.path.dirname(os.path.realpath(__file__))
for _ in range(6):
    if os.path.isdir(os.path.join(_d, "lib", "rice")):
        sys.path.insert(0, os.path.join(_d, "lib"))
        break
    _d = os.path.dirname(_d)

# also honour an explicit override (rice-theme wrapper sets this)
_p = os.environ.get("RICE_LIB")
if _p and os.path.isdir(os.path.join(_p, "rice")):
    sys.path.insert(0, _p)

try:
    from rice.cli import main
except ModuleNotFoundError:
    sys.stderr.write("theme-set.py: cannot find the rice package (lib/rice/)\n")
    sys.exit(1)

sys.exit(main())
