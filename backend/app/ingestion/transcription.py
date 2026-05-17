"""Speech transcription and speaker diarization pipeline.

Implements the local transcription pipeline from SRS §4.2:
1. Acoustic diarization via Pyannote.audio (speaker segmentation)
2. CTranslate2 transcription via Faster-Whisper (speech-to-text)
3. Alignment engine (map text to speaker segments by timestamp overlap)

Usage:
    from app.ingestion.transcription import TranscriptionPipeline

    pipeline = TranscriptionPipeline()
    result = await pipeline.process("recording.wav")
"""

import asyncio
import logging
from pathlib import Path

from app.ingestion.schemas import (
    SpeakerSegment,
    TranscriptChunk,
    TranscriptionResult,
)

logger = logging.getLogger("app.ingestion.transcription")


class TranscriptionPipeline:
    """Local speech-to-text pipeline with speaker diarization.

    Combines Faster-Whisper for transcription and Pyannote.audio
    for speaker diarization. Runs on CPU by default with INT8
    quantization for efficiency on consumer hardware.

    Attributes:
        whisper_model_size: Whisper model variant (e.g., 'large-v3').
        compute_type: Quantization type ('int8', 'float16', 'float32').
        device: Processing device ('cpu' or 'cuda').
    """

    def __init__(
        self,
        whisper_model_size: str = "large-v3",
        compute_type: str = "int8",
        device: str = "cpu",
    ):
        """Initialize the transcription pipeline.

        Args:
            whisper_model_size: Faster-Whisper model size.
            compute_type: CTranslate2 compute type for quantization.
            device: Device to run inference on.
        """
        self.whisper_model_size = whisper_model_size
        self.compute_type = compute_type
        self.device = device
        self._whisper_model = None
        self._diarization_pipeline = None

        logger.info(
            "TranscriptionPipeline configured",
            extra={
                "model": whisper_model_size,
                "compute_type": compute_type,
                "device": device,
            },
        )

    def _load_whisper_model(self):
        """Lazy-load the Faster-Whisper model.

        Deferred loading prevents slow startup and allows graceful
        degradation when the model is not yet downloaded.
        """
        if self._whisper_model is None:
            try:
                from faster_whisper import WhisperModel

                self._whisper_model = WhisperModel(
                    self.whisper_model_size,
                    device=self.device,
                    compute_type=self.compute_type,
                )
                logger.info(
                    "Faster-Whisper model loaded",
                    extra={"model": self.whisper_model_size},
                )
            except ImportError:
                logger.warning(
                    "faster-whisper not installed. "
                    "Install with: pip install faster-whisper"
                )
                raise
            except Exception as e:
                logger.error(
                    "Failed to load Whisper model",
                    extra={"error": str(e)},
                )
                raise

        return self._whisper_model

    def _load_diarization_pipeline(self):
        """Lazy-load the Pyannote diarization pipeline.

        Requires a HuggingFace token for model access.
        Falls back gracefully if pyannote is not available.
        """
        if self._diarization_pipeline is None:
            try:
                from pyannote.audio import Pipeline

                self._diarization_pipeline = Pipeline.from_pretrained(
                    "pyannote/speaker-diarization-3.1"
                )
                logger.info("Pyannote diarization pipeline loaded")
            except ImportError:
                logger.warning(
                    "pyannote.audio not installed. "
                    "Speaker diarization will be unavailable. "
                    "Install with: pip install pyannote.audio"
                )
                return None
            except Exception as e:
                logger.error(
                    "Failed to load diarization pipeline",
                    extra={"error": str(e)},
                )
                return None

        return self._diarization_pipeline

    async def diarize(self, audio_path: str) -> list[SpeakerSegment]:
        """Run speaker diarization on an audio file.

        Identifies speaker turns and outputs millisecond-level
        timestamps for each segment (SRS §4.2 Step 1).

        Args:
            audio_path: Path to the audio file (.wav or .webm).

        Returns:
            List of SpeakerSegment with speaker ID and time boundaries.
            Returns a single segment spanning the full audio if
            diarization is unavailable.
        """
        logger.info("Starting diarization", extra={"audio_path": audio_path})

        pipeline = self._load_diarization_pipeline()

        if pipeline is None:
            # Fallback: single speaker for the entire audio
            logger.warning("Diarization unavailable, using single-speaker fallback")
            return [SpeakerSegment(speaker="SPEAKER_00", start_sec=0.0, end_sec=0.0)]

        # Run diarization in a thread pool to avoid blocking the event loop
        loop = asyncio.get_event_loop()
        diarization = await loop.run_in_executor(None, pipeline, audio_path)

        segments = []
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            segments.append(
                SpeakerSegment(
                    speaker=speaker,
                    start_sec=round(turn.start, 3),
                    end_sec=round(turn.end, 3),
                )
            )

        logger.info(
            "Diarization complete",
            extra={
                "audio_path": audio_path,
                "segment_count": len(segments),
                "speakers": list({s.speaker for s in segments}),
            },
        )

        return segments

    async def transcribe(self, audio_path: str) -> list[dict]:
        """Transcribe audio to text using Faster-Whisper.

        Processes audio using CTranslate2-optimized Whisper model
        with INT8 quantization for CPU efficiency (SRS §4.2 Step 2).

        Args:
            audio_path: Path to the audio file.

        Returns:
            List of dicts with 'start', 'end', and 'text' keys.
        """
        logger.info("Starting transcription", extra={"audio_path": audio_path})

        model = self._load_whisper_model()

        # Run transcription in thread pool
        loop = asyncio.get_event_loop()

        def _transcribe():
            segments, info = model.transcribe(
                audio_path,
                beam_size=5,
                language="en",
                vad_filter=True,
            )
            return [
                {
                    "start": round(seg.start, 3),
                    "end": round(seg.end, 3),
                    "text": seg.text.strip(),
                }
                for seg in segments
                if seg.text.strip()
            ], info.duration

        results, duration = await loop.run_in_executor(None, _transcribe)

        logger.info(
            "Transcription complete",
            extra={
                "audio_path": audio_path,
                "segment_count": len(results),
                "duration_sec": duration,
            },
        )

        return results

    def align_transcript_to_speakers(
        self,
        transcript_segments: list[dict],
        speaker_segments: list[SpeakerSegment],
    ) -> list[TranscriptChunk]:
        """Align transcribed text to speaker segments by timestamp overlap.

        Maps each transcribed text chunk to the speaker whose segment
        has the maximum time overlap (SRS §4.2 Step 3).

        Args:
            transcript_segments: List of dicts with 'start', 'end', 'text'.
            speaker_segments: List of SpeakerSegment from diarization.

        Returns:
            List of TranscriptChunk with speaker labels assigned.
        """
        aligned_chunks = []

        for tseg in transcript_segments:
            t_start = tseg["start"]
            t_end = tseg["end"]
            text = tseg["text"]

            # Find speaker with maximum overlap
            best_speaker = "SPEAKER_UNKNOWN"
            best_overlap = 0.0

            for sseg in speaker_segments:
                overlap_start = max(t_start, sseg.start_sec)
                overlap_end = min(t_end, sseg.end_sec)
                overlap = max(0.0, overlap_end - overlap_start)

                if overlap > best_overlap:
                    best_overlap = overlap
                    best_speaker = sseg.speaker

            aligned_chunks.append(
                TranscriptChunk(
                    speaker=best_speaker,
                    start_sec=t_start,
                    end_sec=t_end,
                    text=text,
                )
            )

        logger.info(
            "Alignment complete",
            extra={
                "chunk_count": len(aligned_chunks),
                "speakers": list({c.speaker for c in aligned_chunks}),
            },
        )

        return aligned_chunks

    async def process(self, audio_path: str) -> TranscriptionResult:
        """Run the full transcription + diarization + alignment pipeline.

        This is the main entry point for processing a meeting recording.
        Orchestrates all three stages of the pipeline (SRS §4.2).

        Args:
            audio_path: Path to the audio file (.wav or .webm).

        Returns:
            TranscriptionResult with speaker-aligned transcript chunks.

        Raises:
            FileNotFoundError: If the audio file doesn't exist.
        """
        path = Path(audio_path)
        if not path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        logger.info("Starting full transcription pipeline", extra={"audio_path": audio_path})

        # Run diarization and transcription concurrently when possible
        speaker_segments = await self.diarize(audio_path)
        transcript_segments = await self.transcribe(audio_path)

        # Align transcripts to speakers
        aligned_chunks = self.align_transcript_to_speakers(
            transcript_segments, speaker_segments
        )

        # Calculate total duration from transcript
        duration_sec = max(
            (seg["end"] for seg in transcript_segments), default=0.0
        )

        speakers = sorted({chunk.speaker for chunk in aligned_chunks})

        result = TranscriptionResult(
            audio_file=audio_path,
            duration_sec=duration_sec,
            chunks=aligned_chunks,
            speakers=speakers,
        )

        logger.info(
            "Full pipeline complete",
            extra={
                "audio_path": audio_path,
                "duration_sec": duration_sec,
                "chunk_count": len(aligned_chunks),
                "speaker_count": len(speakers),
            },
        )

        return result
