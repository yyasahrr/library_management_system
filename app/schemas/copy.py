from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.models.copy import CopyStatus

class CopyBase(BaseModel):
    inventory_code: str
    status: CopyStatus = CopyStatus.AVAILABLE

class CopyCreate(CopyBase):
    publication_edition_id: int

class CopyResponse(CopyBase):
    id: int
    publication_edition_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class CopyUpdate(BaseModel):
    status: Optional[CopyStatus] = None

class BulkCopyCreate(BaseModel):
    publication_edition_id: int
    inventory_codes: List[str]