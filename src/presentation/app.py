import argparse
import os
import sys
from pathlib import Path

from infrastructure.settings.settings import settings

# Add src directory to path for imports
src_dir = Path(__file__).parent.parent
sys.path.insert(0, str(src_dir))

from domain.entities.file import FileType
from domain.entities.track import Track
from domain.states.album_cleaner_state import AlbumCleanerState
from domain.value_objects.language import Language
from infrastructure.settings.settings import Settings
from infrastructure.utils.logger import logger
from presentation.dependencies import AlbumCleanerWorkflowFactory


def load_album_tracks(album_path: str) -> tuple[dict[int, Track], dict[int, Track], str, str]:
    """
    Load audio files from album directory and create Track objects.

    Returns:
        original_tracks, cleaned_tracks, artist, album_name
    """
    import glob
    import re

    # Find audio files
    audio_extensions = ['*.mp3', '*.flac', '*.m4a', '*.wav', '*.aac', '*.ogg']
    audio_files = []
    for ext in audio_extensions:
        audio_files.extend(glob.glob(os.path.join(album_path, ext)))

    # Sort files naturally
    audio_files.sort(key=lambda x: [int(s) if s.isdigit() else s.lower() for s in re.split(r'(\d+)', os.path.basename(x))])

    original_tracks = {}
    cleaned_tracks = {}
    artist = ""
    album_name = os.path.basename(album_path)

    for i, file_path in enumerate(audio_files, 1):
        file_obj = FileType.from_path(file_path)
        track = Track(file=file_obj, track_number=i)

        # Try to extract title from filename
        title = file_obj.name
        # Remove track number prefix if present
        title = re.sub(r'^\d+\s*[-.]?\s*', '', title)
        track.title = title

        original_tracks[i] = track
        cleaned_tracks[i] = track  # Start with same as original

    # Try to extract artist from parent directory
    parent_dir = os.path.dirname(album_path)
    if parent_dir != album_path:  # Not root
        potential_artist = os.path.basename(parent_dir)
        if potential_artist and potential_artist != album_path:
            artist = potential_artist

    return original_tracks, cleaned_tracks, artist, album_name


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Album Cleaner - Clean and align music file names using LLMs"
    )

    parser.add_argument(
        "--base_path", required=True, help="Root directory containing album folders"
    )

    parser.add_argument(
        "--language",
        choices=["English", "Traditional Chinese"],
        default="English",
        help="Language for track names (default: English)",
    )

    parser.add_argument(
        "--output_mode",
        choices=["copy", "in_place"],
        default="copy",
        help="Output mode: copy to cleaned/ folder at same level as parent directory or rename in place (default: copy)",
    )

    parser.add_argument(
        "--llm_provider",
        choices=["openrouter"],
        default="openrouter",
        help="LLM provider to use (default: openrouter)",
    )

    parser.add_argument(
        "--max_retries",
        type=int,
        default=2,
        help="Maximum LLM retry attempts (default: 2)",
    )

    parser.add_argument(
        "--max_business_retries",
        type=int,
        default=2,
        help="Maximum business logic retry attempts (default: 2)",
    )

    parser.add_argument(
        "--max_search_retries",
        type=int,
        default=3,
        help="Maximum Spotify search retry attempts (default: 3)",
    )

    parser.add_argument(
        "--enable_qa_review",
        action="store_true",
        default=True,
        help="Enable LLM quality assurance review (default: True)",
    )

    parser.add_argument(
        "--disable_qa_review",
        action="store_true",
        help="Disable LLM quality assurance review",
    )

    parser.add_argument(
        "--qa_confidence_threshold",
        type=float,
        default=0.6,
        help="Minimum QA confidence score threshold (default: 0.6)",
    )

    parser.add_argument(
        "--pure_translation",
        action="store_true",
        help="Use pure translation mode with OpenCC only, bypassing LLM processing",
    )

    return parser.parse_args()


def main():
    """
    Modern CLI entry point for the Album Cleaner project with Language enum support.
    """

    # Parse command line arguments
    args = parse_arguments()

    # Convert arguments to appropriate types
    base_path = args.base_path
    language = (
        Language.TRADITIONAL_CHINESE
        if args.language == "Traditional Chinese"
        else Language.ENGLISH
    )
    output_mode = args.output_mode
    llm_provider = args.llm_provider
    max_retries = args.max_retries
    max_business_retries = args.max_business_retries
    max_search_retries = args.max_search_retries
    enable_qa_review = args.enable_qa_review and not args.disable_qa_review
    qa_confidence_threshold = args.qa_confidence_threshold

    # Configure logging based on verbosity
    log_level = "DEBUG" if hasattr(args, "verbose") and args.verbose else "INFO"

    # Create workflow
    try:
        factory = AlbumCleanerWorkflowFactory(settings)
        workflow = factory.create_workflow(llm_provider)
        logger.info(f"Initialized album cleaner workflow with {llm_provider} provider")
    except Exception as e:
        logger.error(f"Failed to initialize workflow: {e}")
        sys.exit(1)

    # Process albums
    logger.info(f"Starting album processing in {base_path}")
    logger.info(f"Language: {language.value}, Output mode: {output_mode}")
    if args.pure_translation:
        logger.info(
            "Running in PURE TRANSLATION MODE - using OpenCC only, bypassing LLM processing"
        )
    else:
        logger.info(
            f"QA Review: {'Enabled' if enable_qa_review else 'Disabled'}, Threshold: {qa_confidence_threshold}"
        )
        logger.info(
            f"Retries - LLM: {max_retries}, Business: {max_business_retries}, Search: {max_search_retries}"
        )

    # Find album directories
    album_dirs = []
    for item in os.listdir(base_path):
        item_path = os.path.join(base_path, item)
        if os.path.isdir(item_path):
            album_dirs.append(item_path)

    if not album_dirs:
        logger.error(f"No album directories found in {base_path}")
        sys.exit(1)

    logger.info(f"Found {len(album_dirs)} album directories to process")

    # Process each album
    results = []
    for album_path in album_dirs:
        album_name = os.path.basename(album_path)
        logger.info(f"Processing album: {album_name}")

        # Load tracks from the album directory
        original_tracks, cleaned_tracks, artist, album_name = load_album_tracks(album_path)

        if not original_tracks:
            logger.warning(f"No audio files found in {album_path}, skipping")
            continue

        # Create initial state for this album
        initial_state = AlbumCleanerState(
            album_path=album_path,
            original_name=album_name,
            cleaned_name="",  # Will be filled by the workflow
            original_tracks=original_tracks,
            cleaned_tracks=cleaned_tracks,
            artist=artist,
            query_terms=[],  # Will be filled by search terms extractor
            language=language,
            output_mode=output_mode,
            max_retries=max_retries,
            max_business_retries=max_business_retries,
            max_search_retries=max_search_retries,
            enable_qa_review=enable_qa_review,
            qa_confidence_threshold=qa_confidence_threshold,
            pure_translation=args.pure_translation,
        )

        try:
            # Run the workflow
            final_state = workflow.run(initial_state)
            results.append(final_state)
            logger.info(f"Completed processing album: {album_name}")
        except Exception as e:
            logger.error(f"Failed to process album {album_name}: {e}")
            # Create a failed result
            failed_state = initial_state.copy()
            failed_state.error_message = str(e)
            failed_state.success = False
            results.append(failed_state)

    # Summary
    successful = sum(1 for r in results if r.success)
    total_files = sum(r.files_processed for r in results if r.success)
    total_retries = sum(r.retry_count for r in results)
    total_search_attempts = sum(r.search_attempts for r in results)
    qa_approved_count = sum(1 for r in results if r.qa_approved is True)

    print("\n" + "=" * 60)
    print("PROCESSING SUMMARY")
    print("=" * 60)
    print(f"Albums processed: {successful}/{len(results)}")
    print(f"Files processed: {total_files}")
    print(f"Language: {language.value}")
    print(f"Output mode: {output_mode}")

    if args.pure_translation:
        print(f"Mode: Pure translation (OpenCC only)")
    else:
        print(f"LLM provider: {llm_provider}")
        print(f"Total retries used: {total_retries}")
        print(f"Total search attempts: {total_search_attempts}")
        if enable_qa_review:
            print(f"QA approved albums: {qa_approved_count}/{len(results)}")

    # Show failed albums
    failed = [r for r in results if not r.success]
    if failed:
        print(f"\nFailed albums ({len(failed)}):")
        for result in failed:
            album_name = os.path.basename(result.album_path)
            retry_info = f" (retries: {result.retry_count}, searches: {result.search_attempts})"
            print(f"  ❌ {album_name}: {result.error_message}{retry_info}")

    # Show QA information for successful albums
    if enable_qa_review and successful > 0:
        print(f"\nQuality Assurance Summary:")
        for result in results:
            if result.success and result.qa_confidence is not None:
                album_name = os.path.basename(result.album_path)
                status = "✅" if result.qa_approved else "⚠️"
                print(
                    f"  {status} {album_name}: Confidence {result.qa_confidence:.2f}"
                )

    print("=" * 60)

    if successful == len(results):
        logger.info("🎉 All albums processed successfully!")
        sys.exit(0)
    else:
        logger.warning(f"⚠️  {len(failed)} albums failed to process")
        sys.exit(1)


if __name__ == "__main__":
    main()
