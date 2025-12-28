from typing import List, Optional, Tuple, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from fastapi import HTTPException, status

from app.models.book import Book
from app.models.publication_edition import PublicationEdition
from app.models.copy import Copy, CopyStatus
from app.models.loan import Loan, LoanStatus
from app.schemas.common import ErrorDetail, ErrorResponse

class BookService:
    @staticmethod
    def get_book_availability(db: Session, book_id: int) -> dict:
        """Get book availability information"""
        # Get total and available copies
        total_copies = db.query(func.count(Copy.id)).join(
            PublicationEdition
        ).filter(
            PublicationEdition.book_id == book_id,
            Copy.status != CopyStatus.ARCHIVED
        ).scalar() or 0
        
        available_copies = db.query(func.count(Copy.id)).join(
            PublicationEdition
        ).filter(
            PublicationEdition.book_id == book_id,
            Copy.status == CopyStatus.AVAILABLE
        ).scalar() or 0
        
        # Find nearest due date if no copies available
        nearest_due_date = None
        if available_copies == 0 and total_copies > 0:
            nearest_due = db.query(func.min(Loan.due_date)).join(
                Copy
            ).join(
                PublicationEdition
            ).filter(
                PublicationEdition.book_id == book_id,
                Loan.status == LoanStatus.ACTIVE,
                Loan.due_date > datetime.utcnow()
            ).scalar()
            
            if nearest_due:
                nearest_due_date = nearest_due
        
        return {
            "total_copies": total_copies,
            "available_copies": available_copies,
            "nearest_due_date": nearest_due_date
        }
    
    @staticmethod
    def get_editions_with_availability(db: Session, book_id: int) -> List[dict]:
        """Get editions with availability counts"""
        editions = db.query(PublicationEdition).filter(
            PublicationEdition.book_id == book_id
        ).all()
        
        result = []
        for edition in editions:
            total_copies = db.query(func.count(Copy.id)).filter(
                Copy.publication_edition_id == edition.id,
                Copy.status != CopyStatus.ARCHIVED
            ).scalar() or 0
            
            available_copies = db.query(func.count(Copy.id)).filter(
                Copy.publication_edition_id == edition.id,
                Copy.status == CopyStatus.AVAILABLE
            ).scalar() or 0
            
            result.append({
                "id": edition.id,
                "publication_year": edition.publication_year,
                "publisher": edition.publisher,
                "edition_label": edition.edition_label,
                "isbn": edition.isbn,
                "total_copies": total_copies,
                "available_copies": available_copies
            })
        
        return result
    
    @staticmethod
    def search_books(
        db: Session,
        search: Optional[str] = None,
        category: Optional[str] = None,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        available_only: bool = False,
        sort: str = "newest",
        user_role: str = "user",
        page: int = 1,
        size: int = 20
    ) -> Tuple[List[Book], int]:
        """Search books with filters and pagination"""
        query = db.query(Book)
        
        # Filter out archived books for regular users
        if user_role == "user":
            query = query.filter(Book.is_archived == False)
        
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
        
        # Apply available_only filter
        if available_only:
            # Find books with available copies
            subquery = db.query(PublicationEdition.book_id).join(
                Copy
            ).filter(
                Copy.status == CopyStatus.AVAILABLE
            ).distinct()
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
        
        return books, total
    
    @staticmethod
    def validate_book_for_borrowing(db: Session, book_id: int) -> Tuple[bool, Optional[str]]:
        """Validate if a book can be borrowed"""
        # Check if book exists and is not archived
        book = db.query(Book).filter(Book.id == book_id).first()
        if not book:
            return False, "Book not found"
        
        if book.is_archived:
            return False, "Book is archived and cannot be borrowed"
        
        # Check if book has any available copies
        availability = BookService.get_book_availability(db, book_id)
        if availability["available_copies"] == 0:
            return False, "No available copies"
        
        return True, None