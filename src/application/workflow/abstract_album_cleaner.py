from typing import Protocol

from domain.entities.album import Album


class AbstractAlbumCleanerWorkflow(Protocol):
    """
    Abstract workflow for the content moderation process.

    Orchestrates node execution according to business logic,
    without depending on the underlying graph/orchestration framework.
    """

    def run(self, album: Album, config: dict) -> Album:
        """
        Runs the full album cleaning workflow.
        """
        ...
