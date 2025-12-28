from pydantic import BaseModel
from typing import Optional,List
from datetime import datetime
from app.models.notify_request import NotifyStatus

class NotifyRequestResponse(BaseModel):
    book_id: int
    status: NotifyStatus

class NotifyListItem(BaseModel):
    book_id: int
    book_title: str
    status: NotifyStatus
    created_at: datetime
    updated_at: Optional[datetime] = None

class NotifyListResponse(BaseModel):
    items: List[NotifyListItem]
    page: int
    size: int
    total: int