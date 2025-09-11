from langgraph.graph import END, START, StateGraph

from application.use_cases.album_lookup import AlbumLookup
from application.use_cases.naive_album_cleaner import NaiveAlbumCleaner
from application.use_cases.quality_checker import QualityChecker
from application.use_cases.rag_album_cleaner import RAGAlbumCleaner
from application.use_cases.search_terms_extractor import SearchTermsExtractor
from domain.states.album_cleaner_state import AlbumCleanerState


def create_album_cleaner_workflow(
    search_terms_extractor: SearchTermsExtractor,
    album_lookup: AlbumLookup,
    rag_cleaner: RAGAlbumCleaner,
    naive_cleaner: NaiveAlbumCleaner,
    quality_checker: QualityChecker,
):
    def search_terms_node(state: AlbumCleanerState) -> AlbumCleanerState:
        return search_terms_extractor.extract_search_terms(state)

    def album_lookup_node(state: AlbumCleanerState) -> AlbumCleanerState:
        return album_lookup.lookup_albums(state)

    def rag_cleaner_node(state: AlbumCleanerState) -> AlbumCleanerState:
        return rag_cleaner.clean_files(state)

    def naive_cleaner_node(state: AlbumCleanerState) -> AlbumCleanerState:
        return naive_cleaner.clean_files(state)

    def quality_check_node(state: AlbumCleanerState) -> AlbumCleanerState:
        return quality_checker.check_quality(state)

    def file_operation_node(state: AlbumCleanerState) -> AlbumCleanerState:
        """Handle file operations (copy or rename) based on output_mode."""
        import os
        import shutil

        base_path = os.path.dirname(state.album_path)
        album_name = os.path.basename(state.album_path)

        if state.output_mode == "copy":
            # Create cleaned/ directory at same level as parent
            cleaned_dir = os.path.join(base_path, "cleaned")
            os.makedirs(cleaned_dir, exist_ok=True)
            target_dir = os.path.join(cleaned_dir, album_name)
            os.makedirs(target_dir, exist_ok=True)
        else:  # in_place
            target_dir = state.album_path

        # Copy or rename files
        for track_num, track in state.cleaned_tracks.items():
            if track.title != state.original_tracks[track_num].title:
                # File needs to be renamed
                old_path = track.file.path
                new_name = f"{track_num:02d} {track.title}{track.file.extension}"
                new_path = os.path.join(target_dir, new_name)

                if state.output_mode == "copy":
                    shutil.copy2(old_path, new_path)
                else:
                    os.rename(old_path, new_path)

                # Update the file path in the track
                track.file.path = new_path
                track.file.name = new_name.rsplit('.', 1)[0]

        return state

    def route_after_lookup(state: AlbumCleanerState) -> str:
        if state.official_tracks:
            return "rag_cleaner"
        else:
            return "naive_cleaner"

    def route_after_quality(state: AlbumCleanerState) -> str:
        if state.qc_wrong_list:
            return "search_terms"
        elif state.qc_mis_cleaned:
            if state.official_tracks:
                return "rag_cleaner"
            else:
                return "naive_cleaner"
        else:
            return "file_operation"

    workflow = StateGraph(AlbumCleanerState)

    workflow.add_node("search_terms", search_terms_node)
    workflow.add_node("album_lookup", album_lookup_node)
    workflow.add_node("rag_cleaner", rag_cleaner_node)
    workflow.add_node("naive_cleaner", naive_cleaner_node)
    workflow.add_node("quality_check", quality_check_node)
    workflow.add_node("file_operation", file_operation_node)

    workflow.add_edge(START, "search_terms")
    workflow.add_edge("search_terms", "album_lookup")
    workflow.add_conditional_edges("album_lookup", route_after_lookup)
    workflow.add_edge("rag_cleaner", "quality_check")
    workflow.add_edge("naive_cleaner", "quality_check")
    workflow.add_conditional_edges("quality_check", route_after_quality)
    workflow.add_edge("file_operation", END)

    return workflow.compile()


class AlbumCleanerWorkflow:
    def __init__(
        self,
        search_terms_extractor: SearchTermsExtractor,
        album_lookup: AlbumLookup,
        rag_cleaner: RAGAlbumCleaner,
        naive_cleaner: NaiveAlbumCleaner,
        quality_checker: QualityChecker,
    ):
        self.app = create_album_cleaner_workflow(
            search_terms_extractor, album_lookup, rag_cleaner, naive_cleaner, quality_checker
        )

    def run(self, state: AlbumCleanerState) -> AlbumCleanerState:
        result_dict = self.app.invoke(state) # type: ignore

        # Convert back to AlbumCleanerState
        result_state = AlbumCleanerState(**result_dict)

        # Set result fields
        result_state.success = True
        result_state.files_processed = len(result_state.cleaned_tracks)
        result_state.qa_approved = not result_state.qc_mis_cleaned and not result_state.qc_wrong_list

        return result_state