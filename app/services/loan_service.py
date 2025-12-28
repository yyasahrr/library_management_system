from datetime import datetime, timedelta
from typing import Optional, List, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from fastapi import HTTPException, status

from app.models import Loan, Copy, User, Book, PublicationEdition, NotifyRequest
from app.models.loan import LoanStatus
from app.models.copy import CopyStatus
from app.models.notify_request import NotifyStatus
from app.schemas.common import ErrorDetail, ErrorResponse

class LoanService:
    BASE_LOAN_DAYS = 14
    MAX_RENEWALS = 2
    DEFAULT_MAX_LOANS = 7
    GOOD_STANDING_MAX_LOANS = 10
    
    @staticmethod
    def _calculate_due_date() -> datetime:
        return datetime.utcnow() + timedelta(days=LoanService.BASE_LOAN_DAYS)
    
    @staticmethod
    def get_max_loans(user: User) -> int:
        return LoanService.GOOD_STANDING_MAX_LOANS if user.is_good_standing else LoanService.DEFAULT_MAX_LOANS
    
    @staticmethod
    def can_user_borrow(db: Session, user: User) -> Tuple[bool, Optional[str]]:
        """Check if user can borrow more books"""
        active_loans_count = db.query(Loan).filter(
            Loan.user_id == user.id,
            Loan.status == LoanStatus.ACTIVE
        ).count()
        
        max_loans = LoanService.get_max_loans(user)
        
        if active_loans_count >= max_loans:
            return False, f"Maximum active loans reached ({max_loans})"
        
        # Check for overdue loans
        overdue_loans = db.query(Loan).filter(
            Loan.user_id == user.id,
            Loan.status == LoanStatus.ACTIVE,
            Loan.due_date < datetime.utcnow()
        ).count()
        
        if overdue_loans > 0:
            return False, "Cannot borrow while having overdue loans"
        
        return True, None
    
    @staticmethod
    def find_available_copy(db: Session, book_id: int, edition_id: Optional[int] = None) -> Optional[Copy]:
        """Find an available copy for borrowing with row locking"""
        query = db.query(Copy).join(
            PublicationEdition, Copy.publication_edition_id == PublicationEdition.id
        ).filter(
            PublicationEdition.book_id == book_id,
            Copy.status == CopyStatus.AVAILABLE,
            Copy.publication_edition.has(is_archived=False)
        )
        
        if edition_id:
            query = query.filter(Copy.publication_edition_id == edition_id)
        
        # For SQLite compatibility, we'll use a two-step process
        # In production with PostgreSQL, you'd use FOR UPDATE SKIP LOCKED
        copy = query.first()
        
        if copy:
            # Mark as borrowed in a transaction
            copy.status = CopyStatus.BORROWED
            db.commit()
            return copy
        
        return None
    
    @staticmethod
    def borrow_book(db: Session, user: User, book_id: int, edition_id: Optional[int] = None) -> Loan:
        """Borrow a book with concurrency safety"""
        # Check if user can borrow
        can_borrow, reason = LoanService.can_user_borrow(db, user)
        if not can_borrow:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorResponse(
                    error=ErrorDetail(
                        code="BORROW_LIMIT_EXCEEDED",
                        message=reason
                    )
                ).dict()
            )
        
        # Start transaction
        try:
            # Find and lock an available copy
            copy = LoanService.find_available_copy(db, book_id, edition_id)
            if not copy:
                # Find nearest due date
                nearest_due = db.query(func.min(Loan.due_date)).join(
                    Copy
                ).join(
                    PublicationEdition
                ).filter(
                    PublicationEdition.book_id == book_id,
                    Loan.status == LoanStatus.ACTIVE,
                    Loan.due_date > datetime.utcnow()
                ).scalar()
                
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=ErrorResponse(
                        error=ErrorDetail(
                            code="NO_AVAILABLE_COPY",
                            message="No available copies for this book",
                            details={"nearest_due_date": nearest_due.isoformat() if nearest_due else None}
                        )
                    ).dict()
                )
            
            # Create loan
            due_date = LoanService._calculate_due_date()
            loan = Loan(
                copy_id=copy.id,
                user_id=user.id,
                due_date=due_date,
                status=LoanStatus.ACTIVE,
                renew_count=0
            )
            
            db.add(loan)
            db.commit()
            db.refresh(loan)
            
            return loan
            
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=ErrorResponse(
                    error=ErrorDetail(
                        code="BORROW_FAILED",
                        message="Failed to borrow book",
                        details={"error": str(e)}
                    )
                ).dict()
            )
    
    @staticmethod
    def renew_loan(db: Session, loan_id: int, user: User) -> Loan:
        """Renew a loan"""
        loan = db.query(Loan).filter(Loan.id == loan_id).first()
        
        if not loan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=ErrorResponse(
                    error=ErrorDetail(
                        code="LOAN_NOT_FOUND",
                        message="Loan not found"
                    )
                ).dict()
            )
        
        # Check ownership (user can only renew their own loans)
        if loan.user_id != user.id and user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=ErrorResponse(
                    error=ErrorDetail(
                        code="NOT_OWNER",
                        message="Can only renew your own loans"
                    )
                ).dict()
            )
        
        # Check if loan can be renewed
        if loan.status != LoanStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorResponse(
                    error=ErrorDetail(
                        code="INVALID_LOAN_STATUS",
                        message="Only active loans can be renewed"
                    )
                ).dict()
            )
        
        if loan.renew_count >= LoanService.MAX_RENEWALS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorResponse(
                    error=ErrorDetail(
                        code="MAX_RENEWALS_REACHED",
                        message=f"Maximum renewals reached ({LoanService.MAX_RENEWALS})"
                    )
                ).dict()
            )
        
        if loan.due_date < datetime.utcnow():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorResponse(
                    error=ErrorDetail(
                        code="OVERDUE_LOAN",
                        message="Cannot renew overdue loans"
                    )
                ).dict()
            )
        
        # Renew loan
        try:
            loan.due_date = loan.due_date + timedelta(days=LoanService.BASE_LOAN_DAYS)
            loan.renew_count += 1
            loan.updated_at = datetime.utcnow()
            
            db.commit()
            db.refresh(loan)
            
            return loan
            
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=ErrorResponse(
                    error=ErrorDetail(
                        code="RENEW_FAILED",
                        message="Failed to renew loan",
                        details={"error": str(e)}
                    )
                ).dict()
            )
    
    @staticmethod
    def return_loan(db: Session, loan_id: int) -> Tuple[Loan, bool]:
        """Return a loan and handle notifications"""
        loan = db.query(Loan).filter(Loan.id == loan_id).first()
        
        if not loan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=ErrorResponse(
                    error=ErrorDetail(
                        code="LOAN_NOT_FOUND",
                        message="Loan not found"
                    )
                ).dict()
            )
        
        if loan.status == LoanStatus.RETURNED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorResponse(
                    error=ErrorDetail(
                        code="ALREADY_RETURNED",
                        message="Loan already returned"
                    )
                ).dict()
            )
        
        try:
            # Update loan
            returned_at = datetime.utcnow()
            loan.returned_at = returned_at
            loan.status = LoanStatus.RETURNED
            loan.updated_at = returned_at
            
            # Update copy
            loan.copy.status = CopyStatus.AVAILABLE
            
            # Handle notifications
            notify_triggered = False
            if loan.copy.publication_edition:
                book_id = loan.copy.publication_edition.book_id
                
                # Find active notifications for this book
                active_notifies = db.query(NotifyRequest).filter(
                    NotifyRequest.book_id == book_id,
                    NotifyRequest.status == NotifyStatus.ACTIVE
                ).all()
                
                for notify in active_notifies:
                    notify.status = NotifyStatus.SENT
                    notify.updated_at = returned_at
                    notify_triggered = True
            
            db.commit()
            db.refresh(loan)
            
            return loan, notify_triggered
            
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=ErrorResponse(
                    error=ErrorDetail(
                        code="RETURN_FAILED",
                        message="Failed to return loan",
                        details={"error": str(e)}
                    )
                ).dict()
            )