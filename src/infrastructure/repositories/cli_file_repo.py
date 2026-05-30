import os
import shutil
from typing import List

from natsort import natsorted

from application.repositories.abstract_file_repo import AbstractFileRepository

# Audio file extensions supported
AUDIO_EXTENSIONS = {'.mp3', '.flac', '.m4a', '.wav', '.aac', '.ogg', '.wma', '.alac'}


def is_audio_file(filename: str) -> bool:
    """Check if a file is an audio file based on extension."""
    return os.path.splitext(filename.lower())[1] in AUDIO_EXTENSIONS


class CLIFileRepository(AbstractFileRepository):
    """
    Concrete implementation of AbstractFileRepository for file system operations.
    """

    def __init__(self, base_directory: str):
        """
        Initialize the file repository with an optional base directory.

        Args:
            base_directory: Base directory path, e.g., from command line argument.
                            If None, methods will require full paths.
        """
        self.base_directory = base_directory

    def list_audio_files(self, directory: str) -> List[str]:
        """
        List all audio files in a directory, sorted naturally.

        Args:
            directory: Directory path to search (can be relative to base_directory if set)

        Returns:
            List of audio filenames
        """
        full_dir = (
            os.path.join(self.base_directory, directory)
            if self.base_directory
            else directory
        )
        if not os.path.exists(full_dir):
            return []

        return natsorted(
            [f for f in os.listdir(full_dir) if is_audio_file(f)]
        )

    def copy_file(self, src: str, dst: str) -> None:
        """
        Copy a file from source to destination.

        Args:
            src: Source file path (can be relative to base_directory if set)
            dst: Destination file path (can be relative to base_directory if set)
        """
        full_src = os.path.join(self.base_directory, src) if self.base_directory else src
        full_dst = os.path.join(self.base_directory, dst) if self.base_directory else dst
        # Create destination directory if it doesn't exist
        os.makedirs(os.path.dirname(full_dst), exist_ok=True)
        shutil.copy2(full_src, full_dst)

    def rename_file(self, src: str, dst: str) -> None:
        """
        Rename/move a file from source to destination.

        Args:
            src: Source file path (can be relative to base_directory if set)
            dst: Destination file path (can be relative to base_directory if set)
        """
        full_src = os.path.join(self.base_directory, src) if self.base_directory else src
        full_dst = os.path.join(self.base_directory, dst) if self.base_directory else dst
        # Create destination directory if it doesn't exist
        os.makedirs(os.path.dirname(full_dst), exist_ok=True)
        os.rename(full_src, full_dst)

    def make_dir(self, path: str) -> None:
        """
        Create a directory if it doesn't exist.

        Args:
            path: Directory path to create (can be relative to base_directory if set)
        """
        full_path = os.path.join(self.base_directory, path) if self.base_directory else path
        os.makedirs(full_path, exist_ok=True)

    def get_album_directories(self, base_path: str) -> List[str]:
        """
        Get all album directories in the base path.

        Args:
            base_path: Base directory to search (can be relative to base_directory if set)

        Returns:
            List of album directory paths
        """
        full_base = os.path.join(self.base_directory, base_path) if self.base_directory else base_path
        album_dirs = []
        if not os.path.exists(full_base):
            return album_dirs

        for item in os.listdir(full_base):
            item_path = os.path.join(full_base, item)
            if os.path.isdir(item_path):
                # Check if directory contains audio files
                if self.list_audio_files(item_path):
                    album_dirs.append(item_path)

        return natsorted(album_dirs)
