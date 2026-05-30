from abc import ABC, abstractmethod
from typing import Optional

from domain.entities.album import Album


class AbstractGetAlbumRepository(ABC):
    """Abstract repository for official album data access."""

    @abstractmethod
    def search_album(self, album_name: str, artist_name: Optional[str] = None) -> Optional[Album]:
        """
        Search for an album and return its data.
        
        Args:
            album_name: Name of the album to search for
            artist_name: Optional artist name for disambiguation
            
        Returns:
            Album object with track data, or None if not found
        """
        ...
