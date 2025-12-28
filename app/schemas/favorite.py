from pydantic import BaseModel
from typing import Optional, List  
from datetime import datetime

class FavoriteToggleResponse(BaseModel):
    book_id: int
    is_favorite: bool

class FavoriteBookInfo(BaseModel):
    id: int
    title: str
    authors: str
    categories: List[str]
    cover_image_url: Optional[str] = None

class FavoriteListItem(FavoriteBookInfo):
    favorited_at: datetime

class FavoriteListResponse(BaseModel):
    items: List[FavoriteListItem]
    page: int
    size: int
    total: int