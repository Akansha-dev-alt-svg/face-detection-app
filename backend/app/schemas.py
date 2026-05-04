from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ROI(BaseModel):
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    confidence: Optional[float] = None


class ROIRecordOut(ROI):
    id: int
    stream_id: str
    frame_index: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ProcessedFrame(BaseModel):
    stream_id: str
    frame_index: int
    image: str
    roi: Optional[ROI] = None
