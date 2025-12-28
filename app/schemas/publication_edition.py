from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class PublicationEditionBase(BaseModel):
    publication_year: int
    publisher: Optional[str] = None
    edition_label: Optional[str] = None
    isbn: Optional[str] = None

class PublicationEditionCreate(PublicationEditionBase):
    book_id: int

class PublicationEditionResponse(PublicationEditionBase):
    id: int
    book_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class PublicationEditionUpdate(BaseModel):
    publication_year: Optional[int] = None
    publisher: Optional[str] = None
    edition_label: Optional[str] = None
    isbn: Optional[str] = None