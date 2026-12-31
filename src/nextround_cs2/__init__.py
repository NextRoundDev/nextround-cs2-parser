"""Local Counter-Strike 2 demo analysis."""

from .model import Match
from .parser import parse_demo

__all__ = ["Match", "parse_demo"]
