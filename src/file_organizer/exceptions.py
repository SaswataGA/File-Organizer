"""Custom exception hierarchy for the File Organizer application."""


class FileOrganizerError(Exception):
    """Base exception for all application-specific errors."""


class InvalidPathError(FileOrganizerError):
    """Raised when a given source/destination path is invalid or missing."""


class ConfigError(FileOrganizerError):
    """Raised when the rules configuration file is missing or malformed."""


class BackupError(FileOrganizerError):
    """Raised when a backup operation fails."""


class UndoError(FileOrganizerError):
    """Raised when there is nothing to undo, or the undo log is corrupted."""


class DedupeError(FileOrganizerError):
    """Raised when duplicate detection fails unexpectedly."""
