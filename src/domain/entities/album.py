"""
Core domain entity representing a music album.
"""

from dataclasses import dataclass
from typing import Dict, Optional, List

from domain.entities.track import Track


@dataclass
class Album:
    """Represents a music album with its core properties."""

    name: str
    tracks: List[str]  # List of track titles in order
    artist: Optional[str] = None
    year: Optional[int] = None

    def __post_init__(self):
        """Validate album data after initialization."""
        if not self.name:
            raise ValueError("Album name cannot be empty")
        if not self.tracks:
            raise ValueError("Album must have at least one track")
