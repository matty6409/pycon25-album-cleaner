from typing import Dict, List

from pydantic import BaseModel

from domain.entities.track import Track
from domain.value_objects.language import Language


class AlbumCleanerState(BaseModel):
    album_path: str
    original_name: str
    cleaned_name: str

    original_tracks: Dict[int, Track]
    cleaned_tracks: Dict[int, Track]

    artist: str

    query_terms: List[str]

    # Staging fields for official data
    official_album_name: str = ""
    official_tracks: Dict[int, str] = {}  # track_num to official title

    qc_mis_cleaned: bool = False
    qc_wrong_list: bool = True
    qc_comments: List[str] = []

    language: Language = Language.ENGLISH

    # Processing configuration
    output_mode: str = "copy"
    max_retries: int = 2
    max_business_retries: int = 2
    max_search_retries: int = 3
    enable_qa_review: bool = True
    qa_confidence_threshold: float = 0.6
    pure_translation: bool = False

    # Error handling
    error_message: str = ""

    # Processing results
    success: bool = False
    files_processed: int = 0
    retry_count: int = 0
    search_attempts: int = 0
    qa_approved: bool = False
    qa_confidence: float = 0.0