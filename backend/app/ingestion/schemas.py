"""Pydantic schemas for the ingestion module.

Defines request/response models for file uploads, meeting bot dispatch,
Confluence sync configuration, and transcription pipeline outputs.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


# ── Enums ─────────────────────────────────────────────────

class IngestionStatus(str, Enum):
    """Status values for ingestion jobs."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class MeetingPlatform(str, Enum):
    """Supported meeting platforms."""

    ZOOM = "zoom"
    TEAMS = "teams"
    MEET = "meet"


class RecordingStatus(str, Enum):
    """Status values for meeting recordings."""

    PENDING = "pending"
    RECORDING = "recording"
    TRANSCRIBING = "transcribing"
    COMPLETED = "completed"
    FAILED = "failed"


# ── Transcription Models ─────────────────────────────────

class SpeakerSegment(BaseModel):
    """A single speaker segment from diarization.

    Attributes:
        speaker: Speaker identifier (e.g., 'SPEAKER_00').
        start_sec: Segment start time in seconds.
        end_sec: Segment end time in seconds.
    """

    speaker: str
    start_sec: float
    end_sec: float


class TranscriptChunk(BaseModel):
    """A chunk of transcribed text aligned with a speaker.

    Attributes:
        speaker: Speaker identifier.
        start_sec: Start time in seconds.
        end_sec: End time in seconds.
        text: Transcribed text content.
    """

    speaker: str
    start_sec: float
    end_sec: float
    text: str


class TranscriptionResult(BaseModel):
    """Full transcription result with speaker-aligned chunks.

    Attributes:
        audio_file: Path to the source audio file.
        duration_sec: Total audio duration in seconds.
        chunks: List of speaker-aligned transcript chunks.
        speakers: List of unique speaker identifiers found.
    """

    audio_file: str
    duration_sec: float
    chunks: list[TranscriptChunk]
    speakers: list[str]


# ── File Upload Models ────────────────────────────────────

class FileUploadRequest(BaseModel):
    """Request model for file upload metadata.

    Attributes:
        allowed_sids: SIDs permitted to access the document.
        denied_sids: SIDs explicitly denied access.
    """

    allowed_sids: list[str] = Field(default=["builtin\\everyone"])
    denied_sids: list[str] = Field(default=[])


class IngestionJobResponse(BaseModel):
    """Response model for an ingestion job.

    Attributes:
        id: Unique job identifier.
        filename: Original filename.
        file_type: File MIME type or extension.
        status: Current processing status.
        chunk_count: Number of chunks produced.
        error_message: Error details if failed.
        created_at: Job creation timestamp.
    """

    id: str
    filename: str
    file_type: str
    status: IngestionStatus
    chunk_count: int = 0
    error_message: str | None = None
    created_at: str


# ── Meeting Bot Models ────────────────────────────────────

class MeetingBotDispatchRequest(BaseModel):
    """Request model for dispatching a meeting recording bot.

    Attributes:
        meeting_url: URL of the meeting to join.
        platform: Meeting platform (zoom, teams, meet).
        allowed_sids: SIDs permitted to access the transcript.
    """

    meeting_url: str
    platform: MeetingPlatform
    allowed_sids: list[str] = Field(default=["builtin\\everyone"])


class MeetingRecordingResponse(BaseModel):
    """Response model for a meeting recording job.

    Attributes:
        id: Unique recording identifier.
        meeting_url: URL of the meeting.
        platform: Meeting platform.
        status: Current recording/transcription status.
        transcript_chunk_count: Number of transcript chunks produced.
        error_message: Error details if failed.
        created_at: Recording creation timestamp.
    """

    id: str
    meeting_url: str
    platform: MeetingPlatform
    status: RecordingStatus
    transcript_chunk_count: int = 0
    error_message: str | None = None
    created_at: str


# ── Confluence Models ─────────────────────────────────────

class ConfluenceSyncConfigRequest(BaseModel):
    """Request model for configuring a Confluence sync.

    Attributes:
        space_key: Confluence space key to sync.
        confluence_url: Base URL of the Confluence instance.
        auth_method: Authentication method (pat or oauth2).
        token: Authentication token (will be encrypted at rest).
        sync_interval_minutes: Auto-sync interval in minutes.
    """

    space_key: str
    confluence_url: str
    auth_method: str = "pat"
    token: str
    sync_interval_minutes: int = 60


class ConfluenceSyncConfigResponse(BaseModel):
    """Response model for a Confluence sync configuration.

    Attributes:
        id: Unique config identifier.
        space_key: Confluence space key.
        confluence_url: Base URL of the Confluence instance.
        auth_method: Authentication method used.
        sync_interval_minutes: Auto-sync interval in minutes.
        last_synced_at: Timestamp of the last successful sync.
        is_active: Whether the sync is enabled.
    """

    id: str
    space_key: str
    confluence_url: str
    auth_method: str
    sync_interval_minutes: int
    last_synced_at: str | None = None
    is_active: bool = True
