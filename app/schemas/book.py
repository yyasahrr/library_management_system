from pydantic import BaseModel, HttpUrl
from typing import Optional, List
from datetime import datetime

# Base
class BookBase(BaseModel):
    title: str
    authors: str
    categories: List[str] = []
    short_summary: Optional[str] = None
    long_summary: Optional[str] = None
    cover_image_url: Optional[HttpUrl] = None
    audio_intro_url: Optional[HttpUrl] = None

# Create/Update
class BookCreate(BookBase):
    pass

class BookUpdate(BaseModel):
    title: Optional[str] = None
    authors: Optional[str] = None
    categories: Optional[List[str]] = None
    short_summary: Optional[str] = None
    long_summary: Optional[str] = None
    cover_image_url: Optional[HttpUrl] = None
    audio_intro_url: Optional[HttpUrl] = None
    is_archived: Optional[bool] = None

# Response Model
class BookResponse(BaseModel):
    id: int
    title: str
    authors: str
    categories: List[str]
    short_summary: Optional[str] = None
    long_summary: Optional[str] = None
    cover_image_url: Optional[HttpUrl] = None
    audio_intro_url: Optional[HttpUrl] = None
    is_archived: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True  # برای compatibility با SQLAlchemy models

# Availability
class BookAvailability(BaseModel):
    total_copies: int
    available_copies: int
    nearest_due_date: Optional[datetime] = None

# List Item
class BookListItem(BaseModel):
    id: int
    title: str
    authors: str
    categories: List[str]
    cover_image_url: Optional[HttpUrl] = None
    is_archived: bool
    total_copies: int
    available_copies: int

class BookListResponse(BaseModel):
    items: List[BookListItem]
    page: int
    size: int
    total: int

# Detail
class EditionAvailability(BaseModel):
    id: int
    publication_year: int
    publisher: Optional[str] = None
    edition_label: Optional[str] = None
    isbn: Optional[str] = None
    total_copies: int
    available_copies: int

class BookDetailResponse(BookBase):
    id: int
    is_archived: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    availability: BookAvailability
    editions: List[EditionAvailability]