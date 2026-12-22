"""Recognise which lab test a printed row reports, or abstain."""

from .normaliser import VERSION as __version__
from .normaliser import normalise

__all__ = ["__version__", "normalise"]
