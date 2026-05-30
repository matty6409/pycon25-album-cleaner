"""
Spotify repository for searching and fetching album data.
"""

from typing import Optional

import spotipy
from spotipy.oauth2 import SpotifyClientCredentials

from application.repositories.abstract_get_album_repo import AbstractGetAlbumRepository
from domain.entities.album import Album
from infrastructure.utils.logger import logger


class SpotifyGetAlbumRepository(AbstractGetAlbumRepository):
    """
    Concrete implementation of AbstractGetAlbumRepository using Spotify API.
    Retrieves official album data by album name and optional artist.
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
                requests_timeout=10
            )
            logger.info("Spotify client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Spotify client: {e}")
            raise

    def search_album(self, album_name: str, artist_name: Optional[str] = None) -> Optional[Album]:
        """
        Search Spotify for an album and return its track list.

        Args:
            album_name: Name of the album to search for
            artist_name: Optional artist name to disambiguate search

        Returns:
            Album object with track titles, or None if not found
        """
        try:
            # Build search query
            query = f'album:"{album_name}"'
            if artist_name:
                query += f' artist:"{artist_name}"'
            
            logger.info(f"Searching Spotify with query: {query}")

            # Search for albums
            results = self.spotify.search(q=query, type="album", limit=5)

            if not results or not results["albums"]["items"]:
                logger.warning(f"No albums found for query: {query}")
                return None

            # Get the best match (first result)
            album = results["albums"]["items"][0]
            album_id = album["id"]
            spotify_artist = album["artists"][0]["name"]
            spotify_album_name = album["name"]
            spotify_year = album.get("release_date", "").split("-")[0] if album.get("release_date") else None

            # Get tracks for the album
            tracks_result = self.spotify.album_tracks(album_id)
            if not tracks_result or "items" not in tracks_result:
                logger.warning(f"Failed to retrieve tracks for album ID {album_id}")
                return None
            
            track_titles = [track["name"] for track in tracks_result["items"]]

            logger.info(
                f"Found album: {spotify_artist} - {spotify_album_name} with {len(track_titles)} tracks"
            )

            # Create and return Album object
            album_obj = Album(
                name=spotify_album_name,
                tracks=track_titles,
                artist=spotify_artist,
                year=int(spotify_year) if spotify_year and spotify_year.isdigit() else None
            )

            return album_obj

        except Exception as e:
            logger.error(f"Spotify search failed: {e}")
            return None