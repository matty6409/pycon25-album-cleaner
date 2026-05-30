"""
Use case for renaming album files based on Spotify data.
"""

import os
import shutil
from pathlib import Path
from typing import Optional, List, Tuple

from application.repositories.abstract_file_repo import AbstractFileRepository
from domain.entities.album import Album
from domain.entities.track import Track
from domain.entities.file import FileType
from infrastructure.repositories.spotify_get_album_repo import SpotifyGetAlbumRepository
from infrastructure.services.wav_metadata_writer import WAVMetadataWriter
from infrastructure.utils.logger import logger


class AlbumRenamer:
    """
    Orchestrates the simplified album renaming pipeline:
    Load files → Search Spotify → Validate count → Rename files → Update metadata → Rename folder
    """

    def __init__(
        self,
        spotify_repo: SpotifyGetAlbumRepository,
        file_repo: AbstractFileRepository,
    ):
        """
        Initialize the album renamer.

        Args:
            spotify_repo: Spotify repository for album search
            file_repo: File repository for file operations
        """
        self.spotify_repo = spotify_repo
        self.file_repo = file_repo

    def run(
        self,
        album_path: str,
        album_name: str,
        artist_name: Optional[str] = None,
        dry_run: bool = False,
    ) -> Tuple[bool, str, dict]:
        """
        Execute the album renaming pipeline.

        Args:
            album_path: Path to the album directory
            album_name: Name of the album to search for
            artist_name: Optional artist name for disambiguation
            dry_run: If True, show what would happen without making changes

        Returns:
            Tuple of (success: bool, message: str, results: dict)
        """
        try:
            # Step 1: Validate and load local audio files
            logger.info(f"Loading audio files from: {album_path}")
            local_files = self._load_audio_files(album_path)

            if not local_files:
                return False, f"No audio files found in {album_path}", {}

            logger.info(f"Found {len(local_files)} audio files")

            # Step 2: Search Spotify for the album
            logger.info(f"Searching Spotify for album: {album_name}")
            spotify_album = self.spotify_repo.search_album(album_name, artist_name)

            if not spotify_album:
                return False, f"Album '{album_name}' not found on Spotify", {}

            logger.info(f"Found Spotify album: {spotify_album.artist} - {spotify_album.name}")

            # Step 3: Validate track count
            local_count = len(local_files)
            spotify_count = len(spotify_album.tracks)

            logger.info(f"Track count - Local: {local_count}, Spotify: {spotify_count}")

            if local_count != spotify_count:
                logger.warning(f"Track count mismatch: {local_count} local vs {spotify_count} Spotify")
                # In simplified version, we'll continue but warn the user
                # In interactive mode, this would prompt the user
                count_match = False
            else:
                count_match = True

            # Step 4: Create track mapping (local file -> Spotify track info)
            track_mapping = self._create_track_mapping(local_files, spotify_album)

            # Step 5: Rename files and update metadata
            if not dry_run:
                rename_results = self._rename_and_tag_files(track_mapping, album_path)
                if not rename_results["success"]:
                    return False, f"Failed to rename files: {rename_results['error']}", rename_results

                # Step 6: Rename folder
                folder_rename_result = self._rename_folder(
                    album_path,
                    spotify_album.artist,
                    spotify_album.name,
                )
                if not folder_rename_result:
                    logger.warning(f"Failed to rename folder, but file operations succeeded")

                logger.info("Album renaming completed successfully")
                return True, "Album renaming completed successfully", {
                    "album_path": album_path,
                    "artist": spotify_album.artist,
                    "album": spotify_album.name,
                    "files_renamed": len(track_mapping),
                    "count_match": count_match,
                }
            else:
                # Dry run mode: just show what would happen
                logger.info("DRY RUN MODE - No changes will be made")
                preview = self._preview_changes(track_mapping, spotify_album, album_path)
                return True, "Dry run completed - preview shown above", preview

        except Exception as e:
            logger.error(f"Album renaming failed: {e}")
            return False, f"Album renaming failed: {e}", {}

    def _load_audio_files(self, album_path: str) -> List[Tuple[str, str]]:
        """
        Load audio files from album directory.

        Returns:
            List of (file_path, file_name) tuples, sorted naturally
        """
        audio_extensions = ('.mp3', '.flac', '.m4a', '.wav', '.aac', '.ogg')
        files = []

        try:
            for file_name in os.listdir(album_path):
                if file_name.lower().endswith(audio_extensions):
                    file_path = os.path.join(album_path, file_name)
                    if os.path.isfile(file_path):
                        files.append((file_path, file_name))

            # Sort naturally (01, 02, ... not just alphabetically)
            files.sort(key=lambda x: self._natural_sort_key(x[1]))
            return files

        except Exception as e:
            logger.error(f"Failed to load audio files: {e}")
            return []

    @staticmethod
    def _natural_sort_key(filename: str):
        """Generate a natural sort key for filenames."""
        import re
        def convert(text):
            return int(text) if text.isdigit() else text.lower()
        return [convert(c) for c in re.split(r'(\d+)', filename)]

    def _create_track_mapping(
        self,
        local_files: List[Tuple[str, str]],
        spotify_album: Album,
    ) -> List[dict]:
        """
        Create mapping of local files to Spotify track info.

        Returns:
            List of dicts with: original_path, original_name, new_name, track_number, title, artist, album, year
        """
        mapping = []
        num_files = len(local_files)
        num_tracks = len(spotify_album.tracks)
        num_to_process = min(num_files, num_tracks)

        for i in range(num_to_process):
            file_path, file_name = local_files[i]
            track_number = i + 1
            track_title = spotify_album.tracks[i]

            # Create new filename: NN Track Title.extension
            file_ext = Path(file_path).suffix
            new_name = f"{track_number:02d} {track_title}{file_ext}"

            mapping.append({
                "original_path": file_path,
                "original_name": file_name,
                "new_name": new_name,
                "track_number": track_number,
                "title": track_title,
                "artist": spotify_album.artist,
                "album": spotify_album.name,
                "year": spotify_album.year,
            })

        return mapping

    def _rename_and_tag_files(self, track_mapping: List[dict], album_path: str) -> dict:
        """
        Rename files and update their metadata tags.

        Returns:
            Dict with success status and error message if any
        """
        try:
            for track_info in track_mapping:
                original_path = track_info["original_path"]
                new_name = track_info["new_name"]
                new_path = os.path.join(album_path, new_name)

                # Rename file
                logger.info(f"Renaming: {track_info['original_name']} → {new_name}")
                shutil.move(original_path, new_path)

                # Update metadata (only for WAV files)
                if new_path.lower().endswith('.wav'):
                    WAVMetadataWriter.update_metadata(
                        new_path,
                        title=track_info["title"],
                        artist=track_info["artist"],
                        album=track_info["album"],
                        track_number=track_info["track_number"],
                        year=track_info["year"],
                    )

            return {"success": True, "error": None}

        except Exception as e:
            logger.error(f"Failed to rename/tag files: {e}")
            return {"success": False, "error": str(e)}

    def _rename_folder(self, album_path: str, artist: str, album_name: str) -> bool:
        """
        Rename the album folder to [Artist] Album Name format.

        Returns:
            True if successful, False otherwise
        """
        try:
            parent_dir = os.path.dirname(album_path)
            new_folder_name = f"[{artist}] {album_name}"
            new_album_path = os.path.join(parent_dir, new_folder_name)

            # Only rename if different and doesn't already exist
            if album_path != new_album_path and not os.path.exists(new_album_path):
                logger.info(f"Renaming folder: {os.path.basename(album_path)} → {new_folder_name}")
                shutil.move(album_path, new_album_path)
                logger.info(f"Folder renamed to: {new_album_path}")
                return True
            elif os.path.exists(new_album_path):
                logger.warning(f"Target folder already exists: {new_album_path}")
                return False
            else:
                logger.info(f"Folder is already named: {new_folder_name}")
                return True

        except Exception as e:
            logger.error(f"Failed to rename folder: {e}")
            return False

    def _preview_changes(self, track_mapping: List[dict], spotify_album: Album, album_path: str) -> dict:
        """Generate preview of changes for dry-run mode."""
        logger.info("\n=== DRY RUN PREVIEW ===")
        logger.info(f"Album Path: {album_path}")
        logger.info(f"New Folder Name: [{spotify_album.artist}] {spotify_album.name}")
        logger.info("\nFile Renames:")
        for i, track in enumerate(track_mapping, 1):
            logger.info(f"  {i}. {track['original_name']} → {track['new_name']}")
            logger.info(f"     Metadata: {track['title']} | {track['artist']} | {track['album']} | Track {track['track_number']}")
        logger.info("=== END PREVIEW ===\n")

        return {
            "preview_file_count": len(track_mapping),
            "new_folder_name": f"[{spotify_album.artist}] {spotify_album.name}",
            "file_renames": [
                {
                    "original": track["original_name"],
                    "new": track["new_name"],
                }
                for track in track_mapping
            ],
        }
