"""
Simplified CLI entry point for the Album Renamer.
"""

import argparse
import os
import sys
from pathlib import Path

# Add src directory to path for imports
src_dir = Path(__file__).parent.parent
sys.path.insert(0, str(src_dir))

from infrastructure.settings.settings import settings
from infrastructure.repositories.spotify_get_album_repo import SpotifyGetAlbumRepository
from infrastructure.repositories.cli_file_repo import CLIFileRepository
from application.use_cases.album_renamer import AlbumRenamer
from infrastructure.utils.logger import logger


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Album Renamer - Rename album files and folders based on Spotify data"
    )

    parser.add_argument(
        "--path",
        default="/Users/matthewyuen/Music/Rips",
        help="Path to the album directory to process (default: /Users/matthewyuen/Music/Rips)",
    )

    parser.add_argument(
        "--album",
        required=True,
        help="Name of the album to search for on Spotify",
    )

    parser.add_argument(
        "--artist",
        default=None,
        help="Artist name (optional, for disambiguation if multiple albums with same name)",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would happen without making any changes",
    )

    return parser.parse_args()


def main():
    """
    Main entry point for the simplified album renamer.
    """
    args = parse_arguments()

    # Validate path
    album_path = args.path
    if not os.path.isdir(album_path):
        logger.error(f"Album path does not exist: {album_path}")
        sys.exit(1)

    logger.info(f"Album path: {album_path}")
    logger.info(f"Searching for album: {args.album}")
    if args.artist:
        logger.info(f"Artist: {args.artist}")
    if args.dry_run:
        logger.info("Running in DRY RUN mode - no changes will be made")

    # Initialize services
    try:
        spotify_repo = SpotifyGetAlbumRepository(
            client_id=settings.spotify_client_id,
            client_secret=settings.spotify_client_secret,
        )
        file_repo = CLIFileRepository(base_directory=album_path)
        logger.info("Services initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize services: {e}")
        sys.exit(1)

    # Create and run album renamer
    renamer = AlbumRenamer(spotify_repo, file_repo)

    try:
        success, message, results = renamer.run(
            album_path=album_path,
            album_name=args.album,
            artist_name=args.artist,
            dry_run=args.dry_run,
        )

        if success:
            logger.info(f"✅ {message}")
            print("\n" + "=" * 60)
            print("SUCCESS")
            print("=" * 60)
            if results:
                print(f"Album: {results.get('album', 'Unknown')}")
                print(f"Artist: {results.get('artist', 'Unknown')}")
                print(f"Files renamed: {results.get('files_renamed', 0)}")
            print("=" * 60)
            sys.exit(0)
        else:
            logger.error(f"❌ {message}")
            print("\n" + "=" * 60)
            print("FAILED")
            print("=" * 60)
            print(f"Error: {message}")
            print("=" * 60)
            sys.exit(1)

    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

