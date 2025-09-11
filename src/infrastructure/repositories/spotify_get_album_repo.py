from typing import List, Optional, Tuple

import spotipy
from spotipy.oauth2 import SpotifyClientCredentials

from application.repositories.abstract_get_album_repo import AbstractGetAlbumRepository
from domain.entities.track import Track
from domain.states.album_cleaner_state import AlbumCleanerState
from infrastructure.utils.logger import logger


class SpotifyGetAlbumRepository(AbstractGetAlbumRepository):
    """
    Concrete implementation of AbstractGetAlbumRepository using Spotify API.
    Retrieves official album data using pre-extracted query terms from the state.
    """

    def __init__(self, client_id: str, client_secret: str):
        """
        Initialize Spotify repository with credentials.

        Args:
            client_id: Spotify API client ID
            client_secret: Spotify API client secret
        """
        self.client_id = client_id
        self.client_secret = client_secret
        self._init_spotify_client()

    def _init_spotify_client(self) -> None:
        """Initialize Spotify client with credentials."""
        try:
            client_credentials_manager = SpotifyClientCredentials(
                client_id=self.client_id,
                client_secret=self.client_secret,
            )
            self.spotify = spotipy.Spotify(
                client_credentials_manager=client_credentials_manager,
                requests_timeout=10  # Add 10-second timeout
            )
            logger.info("Spotify client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Spotify client: {e}")
            raise

    def _execute_search(self, query: str) -> Optional[Tuple[str, str, List[str]]]:
        """
        Execute a single Spotify search with the given query.

        Args:
            query: Spotify search query

        Returns:
            Tuple of (clean_artist_name, clean_album_name, track_names) or None if not found
        """
        try:
            logger.info(f"Searching Spotify with query: {query}")

            # Search for albums
            results = self.spotify.search(q=query, type="album", limit=10)

            if not results or not results["albums"]["items"]:
                logger.warning(f"No albums found for query: {query}")
                return None

            # Get the best match (first result)
            album = results["albums"]["items"][0]
            album_id = album["id"]
            clean_artist_name = album["artists"][0]["name"]
            clean_album_name = album["name"]

            # Get tracks for the album
            tracks_result = self.spotify.album_tracks(album_id)
            if not tracks_result or "items" not in tracks_result:
                logger.warning(f"Failed to retrieve tracks for album ID {album_id}")
                return None
            track_names = [track["name"] for track in tracks_result["items"]]

            logger.info(
                f"Found album: {clean_artist_name} - {clean_album_name} with {len(track_names)} tracks"
            )

            return (clean_artist_name, clean_album_name, track_names)

        except Exception as e:
            logger.error(f"Spotify search failed for query {query}: {e}")
            return None

    def get_album_data(self, state: AlbumCleanerState) -> AlbumCleanerState:
        """
        Retrieve official album data from Spotify using query terms from the state.

        Args:
            state: Current album cleaner state containing query terms

        Returns:
            Updated state with official album data (clean artist, album, track names)
        """
        try:
            # Use pre-extracted query terms from the state
            search_terms = state.query_terms

            if not search_terms:
                logger.warning("No query terms found in state")
                return state

            # Try each search term until we find a match
            for term in search_terms:
                result = self._execute_search(term)
                if result:
                    clean_artist, clean_album, track_names = result
                    # Update state with fetched data
                    state.artist = clean_artist  # Update artist
                    state.cleaned_name = clean_album  # Update cleaned album name
                    # Update cleaned_tracks by copying original_tracks and setting titles from official track names
                    cleaned_tracks = {}
                    original_tracks = state.original_tracks
                    num_original = len(original_tracks)
                    num_official = len(track_names)
                    if num_original != num_official:
                        logger.warning(f"Track count mismatch: original {num_original}, official {num_official}. Using min count.")
                    for idx in range(1, min(num_original, num_official) + 1):
                        original_track = original_tracks[idx]
                        official_title = track_names[idx - 1]
                        # Create a new Track with updated title, keeping other fields
                        cleaned_track = Track(
                            file=original_track.file,
                            track_number=original_track.track_number,
                            title=official_title,
                            artist=original_track.artist,
                            duration=original_track.duration
                        )
                        cleaned_tracks[idx] = cleaned_track
                    state.cleaned_tracks = cleaned_tracks
                    logger.info(f"Updated state with official data for {clean_artist} - {clean_album}")
                    return state

            logger.warning(
                f"No albums found after trying {len(search_terms)} search terms"
            )
            return state  # Return unchanged state if not found

        except Exception as e:
            logger.error(
                f"Failed to get album data: {e}"
            )
            return state  # Return unchanged state on error