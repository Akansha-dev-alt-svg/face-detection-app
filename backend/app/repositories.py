from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.models import ROIRecord
from app.schemas import ROI


class ROIRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, stream_id: str, frame_index: int, roi: ROI) -> ROIRecord:
        record = ROIRecord(
            stream_id=stream_id,
            frame_index=frame_index,
            x=roi.x,
            y=roi.y,
            width=roi.width,
            height=roi.height,
            confidence=roi.confidence,
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def list_for_stream(self, stream_id: str, limit: int) -> list[ROIRecord]:
        query: Select[tuple[ROIRecord]] = (
            select(ROIRecord)
            .where(ROIRecord.stream_id == stream_id)
            .order_by(ROIRecord.created_at.desc(), ROIRecord.id.desc())
            .limit(limit)
        )
        return list(self.db.scalars(query))
