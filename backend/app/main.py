import json
import re
import asyncio

from fastapi import Depends, FastAPI, Query, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal, get_db, init_db
from app.repositories import ROIRepository
from app.schemas import ProcessedFrame, ROIRecordOut
from app.streaming import StreamHub
from app.video import FrameDecodeError, FrameProcessor, decode_data_url, encode_data_url

settings = get_settings()
app = FastAPI(title="Real-Time Face Detection Video Streaming")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["*"],
)

stream_hub = StreamHub(queue_size=settings.frame_queue_size)
frame_processor = FrameProcessor()
STREAM_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,80}$")


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/streams/{stream_id}/rois", response_model=list[ROIRecordOut])
def list_rois(
    stream_id: str,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[ROIRecordOut]:
    validate_stream_id(stream_id)
    return ROIRepository(db).list_for_stream(stream_id=stream_id, limit=limit)


@app.websocket("/ws/ingest/{stream_id}")
async def ingest_stream(websocket: WebSocket, stream_id: str) -> None:
    if not is_valid_stream_id(stream_id):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid stream id")
        return

    await websocket.accept()
    frame_index = 0
    try:
        while True:
            message = await websocket.receive()
            try:
                payload = extract_frame_payload(message)
            except FrameDecodeError as exc:
                await websocket.send_json({"type": "error", "detail": str(exc)})
                continue

            if len(payload) > settings.max_frame_bytes:
                await websocket.send_json({"type": "error", "detail": "Frame too large"})
                continue

            try:
                result = await asyncio.to_thread(frame_processor.process, payload)
            except FrameDecodeError as exc:
                await websocket.send_json({"type": "error", "detail": str(exc)})
                continue

            frame_index += 1
            if result.roi:
                with SessionLocal() as db:
                    ROIRepository(db).create(stream_id=stream_id, frame_index=frame_index, roi=result.roi)

            processed = ProcessedFrame(
                stream_id=stream_id,
                frame_index=frame_index,
                image=encode_data_url(result.image_bytes),
                roi=result.roi,
            )
            await stream_hub.publish(stream_id, processed)
            await websocket.send_json(
                {
                    "type": "processed",
                    "frame_index": frame_index,
                    "roi": result.roi.model_dump() if result.roi else None,
                }
            )
    except WebSocketDisconnect:
        return


@app.websocket("/ws/streams/{stream_id}")
async def serve_stream(websocket: WebSocket, stream_id: str) -> None:
    if not is_valid_stream_id(stream_id):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid stream id")
        return

    await websocket.accept()
    queue = await stream_hub.subscribe(stream_id)
    try:
        while True:
            frame = await queue.get()
            await websocket.send_json(frame.model_dump())
    except WebSocketDisconnect:
        return
    finally:
        await stream_hub.unsubscribe(stream_id, queue)


def extract_frame_payload(message: dict) -> bytes:
    if message.get("bytes") is not None:
        return message["bytes"]

    raw_text = message.get("text")
    if raw_text is None:
        raise FrameDecodeError("Expected binary frame or JSON text payload")

    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise FrameDecodeError("Text payload must be JSON") from exc

    image = parsed.get("image")
    if not isinstance(image, str):
        raise FrameDecodeError("JSON payload must include an image data URL")
    return decode_data_url(image)


def validate_stream_id(stream_id: str) -> None:
    if not is_valid_stream_id(stream_id):
        from fastapi import HTTPException

        raise HTTPException(status_code=422, detail="stream_id must be 1-80 URL-safe characters")


def is_valid_stream_id(stream_id: str) -> bool:
    return bool(STREAM_ID_PATTERN.fullmatch(stream_id))
