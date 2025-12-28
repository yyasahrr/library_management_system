from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from datetime import datetime

from app.db.session import get_db
from app.deps import get_current_user, require_user
from app.models.user import User, UserRole
from app.models.loan import Loan, LoanStatus
from app.models.copy import Copy
from app.models.book import Book
from app.models.publication_edition import PublicationEdition
from app.schemas.loan import (
    BorrowRequest, BorrowResponse, RenewResponse, ReturnResponse,
    LoanListResponse, LoanListItem, LoanBookInfo, LoanEditionInfo, LoanCopyInfo
)
from app.schemas.common import ErrorResponse, ErrorDetail
from app.services.loan_service import LoanService

router = APIRouter()

@router.post("/books/{book_id}/borrow", response_model=BorrowResponse)
def borrow_book(
    book_id: int,
    borrow_data: BorrowRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_user)
):
    """Borrow a book (user only)"""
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
    
    # Borrow the book
    loan = LoanService.borrow_book(db, current_user, book_id, borrow_data.publication_edition_id)
    
    return BorrowResponse(
        loan_id=loan.id,
        copy={
            "id": loan.copy.id,
            "inventory_code": loan.copy.inventory_code
        },
        borrowed_at=loan.borrowed_at,
        due_date=loan.due_date,
        renew_count=loan.renew_count,
        status=loan.status
    )

@router.post("/{loan_id}/renew", response_model=RenewResponse)
def renew_loan(
    loan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Renew a loan (owner or admin)"""
    loan = LoanService.renew_loan(db, loan_id, current_user)
    
    return RenewResponse(
        loan_id=loan.id,
        due_date=loan.due_date,
        renew_count=loan.renew_count,
        status=loan.status
    )

@router.post("/{loan_id}/return", response_model=ReturnResponse)
def return_loan(
    loan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Return a loan (admin only)"""
    # Check if user is admin
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ErrorResponse(
                error=ErrorDetail(
                    code="FORBIDDEN",
                    message="Only admins can return loans"
                )
            ).dict()
        )
    
    loan, notify_triggered = LoanService.return_loan(db, loan_id)
    
    return ReturnResponse(
        loan_id=loan.id,
        returned_at=loan.returned_at,
        status=loan.status,
        copy_status=loan.copy.status.value,
        notify_triggered=notify_triggered
    )

@router.get("/me/loans", response_model=LoanListResponse)
def get_my_loans(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    status_filter: Optional[str] = Query(None, description="Filter by status: active, returned, overdue"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size")
):
    """Get current user's loans"""
    query = db.query(Loan).options(
        joinedload(Loan.copy).joinedload(Copy.publication_edition).joinedload(PublicationEdition.book)
    ).filter(Loan.user_id == current_user.id)
    
    # Apply status filter
    if status_filter:
        if status_filter == "overdue":
            query = query.filter(
                Loan.status == LoanStatus.ACTIVE,
                Loan.due_date < datetime.utcnow()
            )
        else:
            query = query.filter(Loan.status == status_filter)
    
    # Get total count
    total = query.count()
    
    # Apply pagination
    offset = (page - 1) * size
    loans = query.order_by(Loan.borrowed_at.desc()).offset(offset).limit(size).all()
    
    # Prepare response items
    items = []
    for loan in loans:
        book = loan.copy.publication_edition.book
        edition = loan.copy.publication_edition
        
        # Check if overdue
        status = loan.status
        if status == LoanStatus.ACTIVE and loan.due_date < datetime.utcnow():
            status = LoanStatus.OVERDUE
        
        items.append(LoanListItem(
            loan_id=loan.id,
            status=status,
            borrowed_at=loan.borrowed_at,
            due_date=loan.due_date,
            renew_count=loan.renew_count,
            book=LoanBookInfo(
                id=book.id,
                title=book.title
            ),
            edition=LoanEditionInfo(
                id=edition.id,
                publication_year=edition.publication_year
            ),
            copy=LoanCopyInfo(
                id=loan.copy.id,
                inventory_code=loan.copy.inventory_code
            )
        ))
    
    return LoanListResponse(
        items=items,
        page=page,
        size=size,
        total=total
    )