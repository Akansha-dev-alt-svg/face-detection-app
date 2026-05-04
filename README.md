# Real-Time Face Detection Video Streaming

Containerized FastAPI + React system that accepts a live browser camera feed, detects the single expected face in each frame without OpenCV, draws the ROI rectangle, stores ROI records in PostgreSQL, and serves both processed frames and ROI data back to the frontend.

Video streaming is implemented by capturing frames from the browser camera and continuously sending them over WebSocket to the backend for processing, enabling real-time video processing through continuous frame streaming over WebSocket.

## Run in five minutes

```bash
docker compose up --build
```
If Docker is not available locally, refer to the no-Docker setup guide: [DOCKER_NOTE.md](DOCKER_NOTE.md).

Open:

- Frontend: http://localhost:5173
- Backend docs: http://localhost:8000/docs

The app asks for camera permission, streams frames to the backend, displays the processed feed, and shows recent ROI rows.

## API Contract

The task-facing API has three endpoints:

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/ws/ingest/{stream_id}` | WebSocket | Receive video frames as binary JPEG/PNG/WebP or JSON `{ "image": "data:image/jpeg;base64,..." }`. Sends ROI acknowledgements. |
| `/ws/streams/{stream_id}` | WebSocket | Serve the latest processed frames as JSON `{ stream_id, frame_index, image, roi }`. |
| `/api/streams/{stream_id}/rois` | GET | Return persisted ROI records, newest first. Supports `?limit=100`. |

Support endpoint:

- `GET /healthz` for container health and smoke checks.

## Backend Design

- FastAPI handles WebSocket ingestion and fan-out.
- `Pillow` decodes frames and draws rectangles.
- `scikit-image` provides LBP cascade face detection. The app does not import or use `cv2` / OpenCV.
- PostgreSQL is the primary database for ROI persistence in the containerized setup.
For local development without Docker, SQLite is used as a lightweight fallback.
- PostgreSQL stores ROI rows with stream id, frame index, bounding box, detector confidence, and timestamp.
- SQLAlchemy owns persistence; the video processing and database layers are separate.

ROI means the minimal axis-aligned bounding box returned by the detector:

```json
{
  "x": 141,
  "y": 62,
  "width": 180,
  "height": 180,
  "confidence": 3.71
}
```

When no face is detected, the processed frame is still returned without a rectangle and no ROI row is written.


Backend:

```bash
cd backend
python -m venv .venv
. .venv/Scripts/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload
```

For Python 3.9 on Windows, install from `requirements.txt` rather than installing packages one by one. The requirements pin `greenlet==3.1.1` so SQLAlchemy can use a prebuilt wheel instead of compiling C extensions locally.

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Tests:

```bash
cd backend
pytest
```

## Architecture Diagram

See [docs/architecture.png](docs/architecture.png) and [docs/architecture.svg](docs/architecture.svg).

## Security Notes

- CORS origins are explicit via `ALLOWED_ORIGINS`.
- WebSocket payload size is bounded before decoding.
- Stream ids are constrained to safe URL token characters.
- Database access is parameterized through SQLAlchemy.
- The frontend does not persist camera frames in browser storage.

## AI Attestation

See [AI_ATTESTATION.md](AI_ATTESTATION.md).

## 💡 Design Choice

The system prioritizes simplicity and reliability by processing frames individually over WebSocket, which mirrors how real-time video pipelines operate internally while avoiding unnecessary complexity.