from abc import ABC, abstractmethod

from domain.states.album_cleaner_state import AlbumCleanerState


class AbstractGetAlbumRepository(ABC):
    """Abstract repository for official album data access."""

    @abstractmethod
    def get_album_data(self, state: AlbumCleanerState) -> AlbumCleanerState:
        """
        Retrieve all album data from the data source.
        """
        ...
