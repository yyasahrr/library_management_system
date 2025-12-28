from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func
from typing import Optional, List
from datetime import datetime

from app.db.session import get_db
from app.deps import get_current_user
from app.models.user import User, UserRole
from app.models.book import Book
from app.models.publication_edition import PublicationEdition
from app.models.copy import Copy, CopyStatus
from app.models.loan import Loan, LoanStatus
from app.schemas.book import (
    BookListResponse, BookListItem, BookDetailResponse, 
    BookAvailability, EditionAvailability
)
from app.schemas.common import ErrorResponse, ErrorDetail
from app.services.book_service import BookService

router = APIRouter()

@router.get("", response_model=BookListResponse)
def list_books(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    search: Optional[str] = Query(None, description="Search in title or authors"),
    category: Optional[str] = Query(None, description="Filter by category"),
    year_from: Optional[int] = Query(None, ge=1000, le=9999, description="Filter by publication year from"),
    year_to: Optional[int] = Query(None, ge=1000, le=9999, description="Filter by publication year to"),
    available_only: bool = Query(False, description="Show only books with available copies"),
    sort: str = Query("newest", description="Sort by: newest, title_asc, author_asc"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size")
):
    """List books with filtering and pagination"""
    query = db.query(Book).filter(Book.is_archived == False)
    
    # Apply search
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                Book.title.ilike(search_term),
                Book.authors.ilike(search_term)
            )
        )
    
    # Apply category filter
    if category:
        query = query.filter(Book.categories.contains(category))
    
    # Apply year filter through publication editions
    if year_from or year_to:
        subquery = db.query(PublicationEdition.book_id).distinct()
        if year_from:
            subquery = subquery.filter(PublicationEdition.publication_year >= year_from)
        if year_to:
            subquery = subquery.filter(PublicationEdition.publication_year <= year_to)
        query = query.filter(Book.id.in_(subquery))
    
    # Apply sorting
    if sort == "title_asc":
        query = query.order_by(Book.title.asc())
    elif sort == "author_asc":
        query = query.order_by(Book.authors.asc())
    else:  # newest
        query = query.order_by(Book.created_at.desc())
    
    # Get total count
    total = query.count()
    
    # Apply pagination
    offset = (page - 1) * size
    books = query.offset(offset).limit(size).all()
    
    # Prepare response items
    items = []
    for book in books:
        availability = BookService.get_book_availability(db, book.id)
        
        # Skip if available_only is True and no available copies
        if available_only and availability["available_copies"] == 0:
            continue
        
        # Parse categories from string
        categories = []
        if book.categories:
            categories = [cat.strip() for cat in book.categories.split(",") if cat.strip()]
        
        items.append(BookListItem(
            id=book.id,
            title=book.title,
            authors=book.authors,
            categories=categories,
            cover_image_url=book.cover_image_url,
            is_archived=book.is_archived,
            total_copies=availability["total_copies"],
            available_copies=availability["available_copies"]
        ))
    
    return BookListResponse(
        items=items,
        page=page,
        size=size,
        total=total
    )

@router.get("/{book_id}", response_model=BookDetailResponse)
def get_book_details(
    book_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get detailed information about a specific book"""
    book = db.query(Book).filter(Book.id == book_id).first()
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                error=ErrorDetail(
                    code="BOOK_NOT_FOUND",
                    message="Book not found"
                )
            ).dict()
        )
    
    # Check if user can view archived books
    if book.is_archived and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                error=ErrorDetail(
                    code="BOOK_NOT_FOUND",
                    message="Book not found"
                )
            ).dict()
        )
    
    # Get availability
    availability = BookService.get_book_availability(db, book_id)
    
    # Get editions with availability
    editions = BookService.get_editions_with_availability(db, book_id)
    
    # Parse categories
    categories = []
    if book.categories:
        categories = [cat.strip() for cat in book.categories.split(",") if cat.strip()]
    
    return BookDetailResponse(
        id=book.id,
        title=book.title,
        authors=book.authors,
        categories=categories,
        short_summary=book.short_summary,
        long_summary=book.long_summary,
        cover_image_url=book.cover_image_url,
        audio_intro_url=book.audio_intro_url,
        is_archived=book.is_archived,
        created_at=book.created_at,
        updated_at=book.updated_at,
        availability=BookAvailability(
            total_copies=availability["total_copies"],
            available_copies=availability["available_copies"],
            nearest_due_date=availability["nearest_due_date"]
        ),
        editions=[
            EditionAvailability(
                id=edition["id"],
                publication_year=edition["publication_year"],
                publisher=edition["publisher"],
                edition_label=edition["edition_label"],
                isbn=edition["isbn"],
                total_copies=edition["total_copies"],
                available_copies=edition["available_copies"]
            ) for edition in editions
        ]
    )