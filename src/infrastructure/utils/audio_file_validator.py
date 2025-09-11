import os


class AudioFileValidator:
    """
    Utility for validating audio file extensions.
    """

    AUDIO_EXTENSIONS = {
        ".dsd",
        ".dff",
        ".dsf",
        ".wav",
        ".aiff",
        ".aif",
        ".flac",
        ".alac",
        ".dts",
        ".thd",
        ".mlp",
        ".mqa",
        ".tak",
        ".ape",
        ".mp3",
        ".aac",
        ".m4a",
        ".ogg",
        ".wma",
    }

    @staticmethod
    def is_audio_file(filename: str) -> bool:
        """
        Check if a filename is a valid audio file.
        :param filename: Filename string
        :return: True if audio file, else False
        """
        ext = os.path.splitext(filename)[1].lower()
        return ext in AudioFileValidator.AUDIO_EXTENSIONS