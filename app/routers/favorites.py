from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from app.db.session import get_db
from app.deps import get_current_user, require_user
from app.models.user import User
from app.models.favorite import Favorite
from app.models.book import Book
from app.schemas.favorite import (
    FavoriteToggleResponse, FavoriteListResponse,
    FavoriteListItem, FavoriteBookInfo
)
from app.schemas.common import ErrorResponse, ErrorDetail

router = APIRouter()

@router.post("/books/{book_id}/favorite", response_model=FavoriteToggleResponse)
def toggle_favorite(
    book_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_user)
):
    """Toggle favorite status for a book (user only)"""
    # Check if book exists and is not archived
    book = db.query(Book).filter(
        Book.id == book_id,
        Book.is_archived == False
    ).first()
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                error=ErrorDetail(
                    code="BOOK_NOT_FOUND",
                    message="Book not found or archived"
                )
            ).dict()
        )
    
    # Check if already favorited
    favorite = db.query(Favorite).filter(
        Favorite.user_id == current_user.id,
        Favorite.book_id == book_id
    ).first()
    
    is_favorite = True
    
    if favorite:
        # Remove from favorites
        db.delete(favorite)
        is_favorite = False
    else:
        # Add to favorites
        favorite = Favorite(
            user_id=current_user.id,
            book_id=book_id
        )
        db.add(favorite)
        is_favorite = True
    
    db.commit()
    
    return FavoriteToggleResponse(
        book_id=book_id,
        is_favorite=is_favorite
    )

@router.get("/me/favorites", response_model=FavoriteListResponse)
def get_my_favorites(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size")
):
    """Get current user's favorite books"""
    query = db.query(Favorite, Book).join(
        Book, Favorite.book_id == Book.id
    ).filter(
        Favorite.user_id == current_user.id,
        Book.is_archived == False
    )
    
    # Get total count
    total = query.count()
    
    # Apply pagination
    offset = (page - 1) * size
    favorites = query.order_by(Favorite.created_at.desc()).offset(offset).limit(size).all()
    
    # Prepare response items
    items = []
    for favorite, book in favorites:
        # Parse categories
        categories = []
        if book.categories:
            categories = [cat.strip() for cat in book.categories.split(",") if cat.strip()]
        
        items.append(FavoriteListItem(
            id=book.id,
            title=book.title,
            authors=book.authors,
            categories=categories,
            cover_image_url=book.cover_image_url,
            favorited_at=favorite.created_at
        ))
    
    return FavoriteListResponse(
        items=items,
        page=page,
        size=size,
        total=total
    )