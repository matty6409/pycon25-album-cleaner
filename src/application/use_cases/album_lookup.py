from application.repositories.abstract_get_album_repo import AbstractGetAlbumRepository
from domain.states.album_cleaner_state import AlbumCleanerState


class AlbumLookup:
    """
    This usecase uses the extracted search terms to lookup official song lists from music databases.
    """

    def __init__(self, get_album_repo: AbstractGetAlbumRepository):
        self.get_album_repo = get_album_repo

    def lookup_albums(self, state: AlbumCleanerState) -> AlbumCleanerState:
        return self.get_album_repo.get_album_data(state)