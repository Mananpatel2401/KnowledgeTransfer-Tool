"""Ingestion API routes.

Provides endpoints for file upload, Confluence sync management,
and meeting bot dispatch (SRS §3.2A, §3.2B).

All routes require authentication (to be wired in Task 2.1).
"""

import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.ingestion.file_processor import FileProcessor
from app.ingestion.schemas import (
    ConfluenceSyncConfigRequest,
    ConfluenceSyncConfigResponse,
    IngestionJobResponse,
    IngestionStatus,
    MeetingBotDispatchRequest,
    MeetingRecordingResponse,
    RecordingStatus,
)

logger = logging.getLogger("app.ingestion.router")

router = APIRouter(prefix="/api/v1/ingest", tags=["Ingestion"])

# Module-level processor instance
_file_processor = FileProcessor()

# Uploads directory
UPLOAD_DIR = Path("./data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/upload", response_model=IngestionJobResponse)
async def upload_file(
    file: UploadFile = File(...),
    allowed_sids: str = Form(default='["builtin\\\\everyone"]'),
    denied_sids: str = Form(default="[]"),
):
    """Upload a document for ingestion into the knowledge base.

    Accepts PDF, TXT, and Markdown files. Tags them with
    permission SIDs and processes them into chunks for indexing.

    Args:
        file: The uploaded file.
        allowed_sids: JSON string of allowed SID list.
        denied_sids: JSON string of denied SID list.

    Returns:
        IngestionJobResponse with job status and metadata.
    """
    import json

    # Validate file type
    filename = file.filename or "unknown"
    ext = Path(filename).suffix.lower()
    if ext not in FileProcessor.SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {ext}. "
            f"Supported: {', '.join(sorted(FileProcessor.SUPPORTED_EXTENSIONS))}",
        )

    # Parse SID lists
    try:
        parsed_allowed = json.loads(allowed_sids)
        parsed_denied = json.loads(denied_sids)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid SID JSON format")

    # Save uploaded file
    job_id = f"job_{uuid.uuid4().hex[:12]}"
    file_path = UPLOAD_DIR / f"{job_id}_{filename}"

    content = await file.read()
    file_path.write_bytes(content)

    logger.info(
        "File uploaded",
        extra={
            "job_id": job_id,
            "file_name": filename,
            "file_size": len(content),
        },
    )

    # Process the file
    try:
        chunks = await _file_processor.process(
            file_path=str(file_path),
            filename=filename,
            uploaded_by="system",  # Will be replaced with auth user in Task 2.1
            allowed_sids=parsed_allowed,
            denied_sids=parsed_denied,
        )

        return IngestionJobResponse(
            id=job_id,
            filename=filename,
            file_type=ext.lstrip("."),
            status=IngestionStatus.COMPLETED,
            chunk_count=len(chunks),
            created_at="now",
        )

    except Exception as e:
        logger.error(
            "File processing failed",
            extra={"job_id": job_id, "error": str(e)},
        )
        return IngestionJobResponse(
            id=job_id,
            filename=filename,
            file_type=ext.lstrip("."),
            status=IngestionStatus.FAILED,
            error_message=str(e),
            created_at="now",
        )


@router.post("/confluence/sync", response_model=ConfluenceSyncConfigResponse)
async def configure_confluence_sync(config: ConfluenceSyncConfigRequest):
    """Configure and trigger a Confluence space sync.

    Sets up the connection to a Confluence space and optionally
    triggers an immediate sync (SRS §3.2B).

    Args:
        config: Confluence sync configuration.

    Returns:
        ConfluenceSyncConfigResponse with config details.
    """
    config_id = f"conf_{uuid.uuid4().hex[:12]}"

    logger.info(
        "Confluence sync configured",
        extra={
            "config_id": config_id,
            "space_key": config.space_key,
            "confluence_url": config.confluence_url,
        },
    )

    return ConfluenceSyncConfigResponse(
        id=config_id,
        space_key=config.space_key,
        confluence_url=config.confluence_url,
        auth_method=config.auth_method,
        sync_interval_minutes=config.sync_interval_minutes,
    )


@router.post("/meeting/dispatch", response_model=MeetingRecordingResponse)
async def dispatch_meeting_bot(request: MeetingBotDispatchRequest):
    """Dispatch a meeting recording bot to capture audio.

    Launches the local Puppeteer-based bot container to join
    the specified meeting and record audio (SRS §4.1).

    Args:
        request: Meeting bot dispatch request.

    Returns:
        MeetingRecordingResponse with recording job status.
    """
    recording_id = f"rec_{uuid.uuid4().hex[:12]}"

    logger.info(
        "Meeting bot dispatch requested",
        extra={
            "recording_id": recording_id,
            "platform": request.platform.value,
            "meeting_url": request.meeting_url,
        },
    )

    # TODO: Integrate with screenappai/meeting-bot Docker container
    return MeetingRecordingResponse(
        id=recording_id,
        meeting_url=request.meeting_url,
        platform=request.platform,
        status=RecordingStatus.PENDING,
        created_at="now",
    )
