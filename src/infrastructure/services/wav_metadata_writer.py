"""
Service for writing metadata to WAV audio files.
"""

from pathlib import Path
from typing import Optional

from mutagen.wave import WAVE
from mutagen.id3 import ID3, TIT2, TPE1, TALB, TRCK, TDRC

from infrastructure.utils.logger import logger


class WAVMetadataWriter:
    """Writes ID3v2 metadata to WAV audio files."""

    @staticmethod
    def update_metadata(
        file_path: str,
        title: Optional[str] = None,
        artist: Optional[str] = None,
        album: Optional[str] = None,
        track_number: Optional[int] = None,
        year: Optional[int] = None,
    ) -> bool:
        """
        Update metadata tags on a WAV file.

        Args:
            file_path: Path to the WAV file
            title: Track title
            artist: Artist name
            album: Album name
            track_number: Track number
            year: Release year

        Returns:
            True if successful, False otherwise
        """
        try:
            path = Path(file_path)
            if not path.exists():
                logger.error(f"File not found: {file_path}")
                return False

            if not path.suffix.lower() == '.wav':
                logger.warning(f"File is not WAV format: {file_path}")
                return False

            # Try to load existing ID3 tags or create new ones
            try:
                audio = WAVE(file_path)
            except Exception:
                # If no ID3 tags exist, create them
                audio = WAVE()

            # Get or create ID3 tags
            if audio.tags is None:
                audio.add_tags()

            tags = audio.tags

            # Update tags
            if title:
                tags["TIT2"] = TIT2(encoding=3, text=[title])
            if artist:
                tags["TPE1"] = TPE1(encoding=3, text=[artist])
            if album:
                tags["TALB"] = TALB(encoding=3, text=[album])
            if track_number is not None:
                tags["TRCK"] = TRCK(encoding=3, text=[str(track_number)])
            if year is not None:
                tags["TDRC"] = TDRC(encoding=3, text=[str(year)])

            # Save tags back to file
            audio.save(file_path, v2_version=4)
            logger.info(f"Updated metadata for: {path.name}")
            return True

        except Exception as e:
            logger.error(f"Failed to update metadata for {file_path}: {e}")
            return False

    @staticmethod
    def batch_update_metadata(
        file_paths: list[str],
        metadata_list: list[dict],
    ) -> dict:
        """
        Update metadata for multiple files.

        Args:
            file_paths: List of file paths
            metadata_list: List of metadata dicts (keys: title, artist, album, track_number, year)

        Returns:
            Dict with success/failure counts and failed file list
        """
        if len(file_paths) != len(metadata_list):
            raise ValueError("file_paths and metadata_list must have same length")

        successful = 0
        failed = 0
        failed_files = []

        for file_path, metadata in zip(file_paths, metadata_list):
            if WAVMetadataWriter.update_metadata(file_path, **metadata):
                successful += 1
            else:
                failed += 1
                failed_files.append(file_path)

        return {
            "successful": successful,
            "failed": failed,
            "failed_files": failed_files,
        }
