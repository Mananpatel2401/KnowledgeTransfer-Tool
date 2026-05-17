"""Tests for the ingestion module schemas and transcription pipeline."""

import pytest

from app.ingestion.schemas import (
    ConfluenceSyncConfigRequest,
    FileUploadRequest,
    IngestionJobResponse,
    IngestionStatus,
    MeetingBotDispatchRequest,
    MeetingPlatform,
    RecordingStatus,
    SpeakerSegment,
    TranscriptChunk,
    TranscriptionResult,
)
from app.ingestion.transcription import TranscriptionPipeline


# ── Schema Tests ──────────────────────────────────────────

class TestIngestionSchemas:
    """Tests for Pydantic schema validation."""

    def test_speaker_segment_creation(self):
        """Verify SpeakerSegment model creation."""
        seg = SpeakerSegment(speaker="SPEAKER_00", start_sec=0.0, end_sec=12.4)
        assert seg.speaker == "SPEAKER_00"
        assert seg.start_sec == 0.0
        assert seg.end_sec == 12.4

    def test_transcript_chunk_creation(self):
        """Verify TranscriptChunk model creation."""
        chunk = TranscriptChunk(
            speaker="SPEAKER_01",
            start_sec=5.0,
            end_sec=10.0,
            text="Hello world",
        )
        assert chunk.speaker == "SPEAKER_01"
        assert chunk.text == "Hello world"

    def test_transcription_result_creation(self):
        """Verify TranscriptionResult model creation."""
        result = TranscriptionResult(
            audio_file="test.wav",
            duration_sec=30.0,
            chunks=[
                TranscriptChunk(
                    speaker="SPEAKER_00", start_sec=0, end_sec=10, text="Hi"
                ),
            ],
            speakers=["SPEAKER_00"],
        )
        assert result.audio_file == "test.wav"
        assert result.duration_sec == 30.0
        assert len(result.chunks) == 1
        assert len(result.speakers) == 1

    def test_file_upload_request_defaults(self):
        """Verify FileUploadRequest has correct defaults."""
        req = FileUploadRequest()
        assert "builtin\\everyone" in req.allowed_sids
        assert req.denied_sids == []

    def test_ingestion_job_response(self):
        """Verify IngestionJobResponse model."""
        job = IngestionJobResponse(
            id="job_001",
            filename="document.pdf",
            file_type="pdf",
            status=IngestionStatus.PENDING,
            created_at="2026-01-01T00:00:00",
        )
        assert job.status == IngestionStatus.PENDING
        assert job.chunk_count == 0

    def test_meeting_bot_dispatch_request(self):
        """Verify MeetingBotDispatchRequest model."""
        req = MeetingBotDispatchRequest(
            meeting_url="https://meet.google.com/abc-def-ghi",
            platform=MeetingPlatform.MEET,
        )
        assert req.platform == MeetingPlatform.MEET

    def test_confluence_sync_config_request(self):
        """Verify ConfluenceSyncConfigRequest model."""
        config = ConfluenceSyncConfigRequest(
            space_key="ENG",
            confluence_url="https://company.atlassian.net",
            token="pat_token_123",
        )
        assert config.space_key == "ENG"
        assert config.auth_method == "pat"
        assert config.sync_interval_minutes == 60

    def test_ingestion_status_enum(self):
        """Verify all IngestionStatus values."""
        assert IngestionStatus.PENDING == "pending"
        assert IngestionStatus.PROCESSING == "processing"
        assert IngestionStatus.COMPLETED == "completed"
        assert IngestionStatus.FAILED == "failed"

    def test_recording_status_enum(self):
        """Verify all RecordingStatus values."""
        assert RecordingStatus.PENDING == "pending"
        assert RecordingStatus.RECORDING == "recording"
        assert RecordingStatus.TRANSCRIBING == "transcribing"
        assert RecordingStatus.COMPLETED == "completed"
        assert RecordingStatus.FAILED == "failed"


# ── Alignment Engine Tests ────────────────────────────────

class TestAlignmentEngine:
    """Tests for the transcript-to-speaker alignment logic."""

    def setup_method(self):
        """Create a pipeline instance for alignment testing."""
        self.pipeline = TranscriptionPipeline()

    def test_single_speaker_alignment(self):
        """Verify alignment with a single speaker."""
        speaker_segments = [
            SpeakerSegment(speaker="SPEAKER_00", start_sec=0.0, end_sec=30.0),
        ]
        transcript_segments = [
            {"start": 0.0, "end": 5.0, "text": "Hello everyone"},
            {"start": 5.0, "end": 10.0, "text": "Welcome to the meeting"},
        ]

        chunks = self.pipeline.align_transcript_to_speakers(
            transcript_segments, speaker_segments
        )

        assert len(chunks) == 2
        assert all(c.speaker == "SPEAKER_00" for c in chunks)
        assert chunks[0].text == "Hello everyone"
        assert chunks[1].text == "Welcome to the meeting"

    def test_multi_speaker_alignment(self):
        """Verify correct speaker assignment with multiple speakers."""
        speaker_segments = [
            SpeakerSegment(speaker="Alice", start_sec=0.0, end_sec=10.0),
            SpeakerSegment(speaker="Bob", start_sec=10.0, end_sec=20.0),
            SpeakerSegment(speaker="Alice", start_sec=20.0, end_sec=30.0),
        ]
        transcript_segments = [
            {"start": 1.0, "end": 8.0, "text": "Let me explain the architecture"},
            {"start": 11.0, "end": 18.0, "text": "What about the database?"},
            {"start": 21.0, "end": 28.0, "text": "Good point, let me address that"},
        ]

        chunks = self.pipeline.align_transcript_to_speakers(
            transcript_segments, speaker_segments
        )

        assert len(chunks) == 3
        assert chunks[0].speaker == "Alice"
        assert chunks[1].speaker == "Bob"
        assert chunks[2].speaker == "Alice"

    def test_overlapping_segments(self):
        """Verify alignment picks speaker with maximum overlap."""
        speaker_segments = [
            SpeakerSegment(speaker="Alice", start_sec=0.0, end_sec=7.0),
            SpeakerSegment(speaker="Bob", start_sec=5.0, end_sec=15.0),
        ]
        # Transcript from 4.0 to 12.0: overlaps Alice by 3s, Bob by 7s
        transcript_segments = [
            {"start": 4.0, "end": 12.0, "text": "This spans two speakers"},
        ]

        chunks = self.pipeline.align_transcript_to_speakers(
            transcript_segments, speaker_segments
        )

        assert len(chunks) == 1
        assert chunks[0].speaker == "Bob"  # Bob has more overlap (7s vs 3s)

    def test_no_speaker_overlap(self):
        """Verify fallback when transcript has no matching speaker segment."""
        speaker_segments = [
            SpeakerSegment(speaker="Alice", start_sec=0.0, end_sec=5.0),
        ]
        # Transcript starts after all speaker segments end
        transcript_segments = [
            {"start": 10.0, "end": 15.0, "text": "No matching speaker"},
        ]

        chunks = self.pipeline.align_transcript_to_speakers(
            transcript_segments, speaker_segments
        )

        assert len(chunks) == 1
        assert chunks[0].speaker == "SPEAKER_UNKNOWN"

    def test_empty_inputs(self):
        """Verify alignment handles empty inputs gracefully."""
        chunks = self.pipeline.align_transcript_to_speakers([], [])
        assert chunks == []

    def test_pipeline_process_file_not_found(self):
        """Verify process raises FileNotFoundError for missing audio."""
        pipeline = TranscriptionPipeline()

        with pytest.raises(FileNotFoundError):
            import asyncio
            asyncio.get_event_loop().run_until_complete(
                pipeline.process("/nonexistent/audio.wav")
            )
