from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.db.session import get_db
from app.deps import get_current_user, require_user
from app.models.user import User
from app.models.notify_request import NotifyRequest, NotifyStatus
from app.models.book import Book
from app.schemas.notify_request import (
    NotifyRequestResponse, NotifyListResponse, NotifyListItem
)
from app.schemas.common import ErrorResponse, ErrorDetail

router = APIRouter()

@router.post("/books/{book_id}/notify", response_model=NotifyRequestResponse)
def request_notification(
    book_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_user)
):
    """Request notification when a book becomes available (user only)"""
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
    
    # Check if active notification already exists
    existing_notify = db.query(NotifyRequest).filter(
        NotifyRequest.user_id == current_user.id,
        NotifyRequest.book_id == book_id,
        NotifyRequest.status == NotifyStatus.ACTIVE
    ).first()
    
    if existing_notify:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                error=ErrorDetail(
                    code="ALREADY_SUBSCRIBED",
                    message="Already subscribed to notifications for this book"
                )
            ).dict()
        )
    
    # Create notification request
    notify_request = NotifyRequest(
        user_id=current_user.id,
        book_id=book_id,
        status=NotifyStatus.ACTIVE
    )
    
    db.add(notify_request)
    db.commit()
    db.refresh(notify_request)
    
    return NotifyRequestResponse(
        book_id=book_id,
        status=notify_request.status
    )

@router.delete("/books/{book_id}/notify", response_model=NotifyRequestResponse)
def cancel_notification(
    book_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_user)
):
    """Cancel notification request for a book"""
    # Find active notification
    notify_request = db.query(NotifyRequest).filter(
        NotifyRequest.user_id == current_user.id,
        NotifyRequest.book_id == book_id,
        NotifyRequest.status == NotifyStatus.ACTIVE
    ).first()
    
    if not notify_request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                error=ErrorDetail(
                    code="NOTIFICATION_NOT_FOUND",
                    message="No active notification found for this book"
                )
            ).dict()
        )
    
    # Update status to canceled
    notify_request.status = NotifyStatus.CANCELED
    notify_request.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(notify_request)
    
    return NotifyRequestResponse(
        book_id=book_id,
        status=notify_request.status
    )

@router.get("/me/notifies", response_model=NotifyListResponse)
def get_my_notifications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    status_filter: Optional[str] = Query(None, description="Filter by status: active, sent, canceled"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size")
):
    """Get current user's notification requests"""
    query = db.query(NotifyRequest, Book).join(
        Book, NotifyRequest.book_id == Book.id
    ).filter(NotifyRequest.user_id == current_user.id)
    
    # Apply status filter
    if status_filter:
        query = query.filter(NotifyRequest.status == status_filter)
    
    # Get total count
    total = query.count()
    
    # Apply pagination
    offset = (page - 1) * size
    notifications = query.order_by(NotifyRequest.created_at.desc()).offset(offset).limit(size).all()
    
    # Prepare response items
    items = []
    for notify_request, book in notifications:
        items.append(NotifyListItem(
            book_id=book.id,
            book_title=book.title,
            status=notify_request.status,
            created_at=notify_request.created_at,
            updated_at=notify_request.updated_at
        ))
    
    return NotifyListResponse(
        items=items,
        page=page,
        size=size,
        total=total
    )