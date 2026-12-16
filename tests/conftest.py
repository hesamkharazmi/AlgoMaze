"""Shared pytest configuration.

The UI tests run headlessly; SDL's dummy driver keeps them independent of any
display server while still exercising real Pygame rendering.
"""

from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest


@pytest.fixture(scope="session", autouse=True)
def initialise_pygame():
    pygame.init()
    yield
    pygame.quit()
