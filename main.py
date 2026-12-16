"""Launch AlgoMaze from a source checkout.

Usage:
    python main.py
    python main.py --light
    python -m algomaze
"""

from __future__ import annotations

import sys

from algomaze.app import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
