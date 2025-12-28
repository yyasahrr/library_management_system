from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from datetime import datetime

from app.db.session import get_db
from app.deps import get_current_user, require_admin
from app.models.user import User, UserRole
from app.models.book import Book
from app.models.publication_edition import PublicationEdition
from app.models.copy import Copy, CopyStatus
from app.models.loan import Loan, LoanStatus
from app.models.favorite import Favorite
from app.models.notify_request import NotifyRequest
from app.schemas.book import BookCreate, BookUpdate, BookResponse
from app.schemas.publication_edition import PublicationEditionCreate, PublicationEditionUpdate, PublicationEditionResponse
from app.schemas.copy import CopyCreate, CopyUpdate, CopyResponse, BulkCopyCreate
from app.schemas.user import UserUpdate, UserResponse
from app.schemas.loan import LoanListResponse, LoanListItem, LoanBookInfo, LoanEditionInfo, LoanCopyInfo
from app.schemas.common import ErrorResponse, ErrorDetail, SuccessResponse, PaginatedResponse

router = APIRouter()

# --- Books Management ---
@router.post("/books", response_model=BookResponse)
def create_book(
    book_data: BookCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Create a new book (admin only)"""
    # Convert categories list to string
    categories_str = ",".join(book_data.categories) if book_data.categories else ""
    
    book = Book(
        title=book_data.title,
        authors=book_data.authors,
        categories=categories_str,
        short_summary=book_data.short_summary,
        long_summary=book_data.long_summary,
        cover_image_url=str(book_data.cover_image_url) if book_data.cover_image_url else None,
        audio_intro_url=str(book_data.audio_intro_url) if book_data.audio_intro_url else None,
        is_archived=False
    )
    
    db.add(book)
    db.commit()
    db.refresh(book)
    
    return BookResponse(
        id=book.id,
        title=book.title,
        authors=book.authors,
        categories=book_data.categories,
        short_summary=book.short_summary,
        long_summary=book.long_summary,
        cover_image_url=book.cover_image_url,
        audio_intro_url=book.audio_intro_url,
        is_archived=book.is_archived,
        created_at=book.created_at,
        updated_at=book.updated_at
    )

@router.patch("/books/{book_id}", response_model=BookResponse)
def update_book(
    book_id: int,
    book_data: BookUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Update a book (admin only)"""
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
    
    # Update fields if provided
    if book_data.title is not None:
        book.title = book_data.title
    if book_data.authors is not None:
        book.authors = book_data.authors
    if book_data.categories is not None:
        book.categories = ",".join(book_data.categories)
    if book_data.short_summary is not None:
        book.short_summary = book_data.short_summary
    if book_data.long_summary is not None:
        book.long_summary = book_data.long_summary
    if book_data.cover_image_url is not None:
        book.cover_image_url = str(book_data.cover_image_url)
    if book_data.audio_intro_url is not None:
        book.audio_intro_url = str(book_data.audio_intro_url)
    if book_data.is_archived is not None:
        book.is_archived = book_data.is_archived
    
    book.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(book)
    
    # Parse categories for response
    categories = []
    if book.categories:
        categories = [cat.strip() for cat in book.categories.split(",") if cat.strip()]
    
    return BookResponse(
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
        updated_at=book.updated_at
    )

# --- Publication Editions Management ---
@router.post("/editions", response_model=PublicationEditionResponse)
def create_edition(
    edition_data: PublicationEditionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Create a new publication edition (admin only)"""
    # Check if book exists
    book = db.query(Book).filter(Book.id == edition_data.book_id).first()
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
    
    # Check if ISBN is unique
    if edition_data.isbn:
        existing = db.query(PublicationEdition).filter(
            PublicationEdition.isbn == edition_data.isbn
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ErrorResponse(
                    error=ErrorDetail(
                        code="ISBN_EXISTS",
                        message="ISBN already exists"
                    )
                ).dict()
            )
    
    edition = PublicationEdition(
        book_id=edition_data.book_id,
        publication_year=edition_data.publication_year,
        publisher=edition_data.publisher,
        edition_label=edition_data.edition_label,
        isbn=edition_data.isbn
    )
    
    db.add(edition)
    db.commit()
    db.refresh(edition)
    
    return PublicationEditionResponse(
        id=edition.id,
        book_id=edition.book_id,
        publication_year=edition.publication_year,
        publisher=edition.publisher,
        edition_label=edition.edition_label,
        isbn=edition.isbn,
        created_at=edition.created_at,
        updated_at=edition.updated_at
    )

# --- Copies Management ---
@router.post("/copies", response_model=CopyResponse)
def create_copy(
    copy_data: CopyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Create a new copy (admin only)"""
    # Check if edition exists
    edition = db.query(PublicationEdition).filter(
        PublicationEdition.id == copy_data.publication_edition_id
    ).first()
    if not edition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                error=ErrorDetail(
                    code="EDITION_NOT_FOUND",
                    message="Publication edition not found"
                )
            ).dict()
        )
    
    # Check if inventory code is unique
    existing = db.query(Copy).filter(
        Copy.inventory_code == copy_data.inventory_code
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                error=ErrorDetail(
                    code="INVENTORY_CODE_EXISTS",
                    message="Inventory code already exists"
                )
            ).dict()
        )
    
    copy = Copy(
        publication_edition_id=copy_data.publication_edition_id,
        inventory_code=copy_data.inventory_code,
        status=copy_data.status
    )
    
    db.add(copy)
    db.commit()
    db.refresh(copy)
    
    return CopyResponse(
        id=copy.id,
        publication_edition_id=copy.publication_edition_id,
        inventory_code=copy.inventory_code,
        status=copy.status,
        created_at=copy.created_at,
        updated_at=copy.updated_at
    )

@router.post("/copies/bulk")
def bulk_create_copies(
    bulk_data: BulkCopyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Create multiple copies at once (admin only)"""
    # Check if edition exists
    edition = db.query(PublicationEdition).filter(
        PublicationEdition.id == bulk_data.publication_edition_id
    ).first()
    if not edition:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                error=ErrorDetail(
                    code="EDITION_NOT_FOUND",
                    message="Publication edition not found"
                )
            ).dict()
        )
    
    created_count = 0
    errors = []
    
    for inventory_code in bulk_data.inventory_codes:
        # Check if inventory code already exists
        existing = db.query(Copy).filter(
            Copy.inventory_code == inventory_code
        ).first()
        
        if existing:
            errors.append(f"Inventory code {inventory_code} already exists")
            continue
        
        copy = Copy(
            publication_edition_id=bulk_data.publication_edition_id,
            inventory_code=inventory_code,
            status=CopyStatus.AVAILABLE
        )
        db.add(copy)
        created_count += 1
    
    db.commit()
    
    return SuccessResponse(
        success=True,
        message=f"Created {created_count} copies successfully",
        data={
            "created": created_count,
            "failed": len(errors),
            "errors": errors if errors else None
        }
    )

# --- Loans Management ---
@router.get("/loans/active", response_model=LoanListResponse)
def get_active_loans(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size")
):
    """Get all active loans (admin only)"""
    query = db.query(Loan).options(
        joinedload(Loan.user),
        joinedload(Loan.copy).joinedload(Copy.publication_edition).joinedload(PublicationEdition.book)
    ).filter(Loan.status == LoanStatus.ACTIVE)
    
    # Get total count
    total = query.count()
    
    # Apply pagination
    offset = (page - 1) * size
    loans = query.order_by(Loan.due_date.asc()).offset(offset).limit(size).all()
    
    # Prepare response items
    items = []
    for loan in loans:
        book = loan.copy.publication_edition.book
        edition = loan.copy.publication_edition
        
        items.append(LoanListItem(
            loan_id=loan.id,
            status=loan.status,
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

@router.get("/loans/overdue", response_model=LoanListResponse)
def get_overdue_loans(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size")
):
    """Get all overdue loans (admin only)"""
    query = db.query(Loan).options(
        joinedload(Loan.user),
        joinedload(Loan.copy).joinedload(Copy.publication_edition).joinedload(PublicationEdition.book)
    ).filter(
        Loan.status == LoanStatus.ACTIVE,
        Loan.due_date < datetime.utcnow()
    )
    
    # Get total count
    total = query.count()
    
    # Apply pagination
    offset = (page - 1) * size
    loans = query.order_by(Loan.due_date.asc()).offset(offset).limit(size).all()
    
    # Prepare response items
    items = []
    for loan in loans:
        book = loan.copy.publication_edition.book
        edition = loan.copy.publication_edition
        
        items.append(LoanListItem(
            loan_id=loan.id,
            status=LoanStatus.OVERDUE,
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

# --- Users Management ---
@router.get("/users", response_model=PaginatedResponse[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
    role: Optional[str] = Query(None, description="Filter by role: admin, user"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size")
):
    """List all users (admin only)"""
    query = db.query(User)
    
    # Apply role filter
    if role:
        query = query.filter(User.role == role)
    
    # Get total count
    total = query.count()
    
    # Apply pagination
    offset = (page - 1) * size
    users = query.order_by(User.created_at.desc()).offset(offset).limit(size).all()
    
    # Prepare response items
    items = []
    for user in users:
        items.append(UserResponse(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            role=user.role,
            is_good_standing=user.is_good_standing,
            created_at=user.created_at,
            updated_at=user.updated_at
        ))
    
    return PaginatedResponse(
        items=items,
        page=page,
        size=size,
        total=total
    )

@router.patch("/users/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    user_data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Update user information (admin only)"""
    # Don't allow updating self
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                error=ErrorDetail(
                    code="CANNOT_UPDATE_SELF",
                    message="Cannot update your own account via this endpoint"
                )
            ).dict()
        )
    
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                error=ErrorDetail(
                    code="USER_NOT_FOUND",
                    message="User not found"
                )
            ).dict()
        )
    
    # Update fields if provided
    if user_data.is_good_standing is not None:
        user.is_good_standing = user_data.is_good_standing
    
    user.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(user)
    
    return UserResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        is_good_standing=user.is_good_standing,
        created_at=user.created_at,
        updated_at=user.updated_at
    )

# --- Statistics ---
@router.get("/stats")
def get_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Get system statistics (admin only)"""
    # Count users
    total_users = db.query(User).count()
    admin_users = db.query(User).filter(User.role == UserRole.ADMIN).count()
    regular_users = db.query(User).filter(User.role == UserRole.USER).count()
    
    # Count books
    total_books = db.query(Book).count()
    archived_books = db.query(Book).filter(Book.is_archived == True).count()
    active_books = total_books - archived_books
    
    # Count copies
    total_copies = db.query(Copy).count()
    available_copies = db.query(Copy).filter(Copy.status == CopyStatus.AVAILABLE).count()
    borrowed_copies = db.query(Copy).filter(Copy.status == CopyStatus.BORROWED).count()
    archived_copies = db.query(Copy).filter(Copy.status == CopyStatus.ARCHIVED).count()
    
    # Count loans
    total_loans = db.query(Loan).count()
    active_loans = db.query(Loan).filter(Loan.status == LoanStatus.ACTIVE).count()
    returned_loans = db.query(Loan).filter(Loan.status == LoanStatus.RETURNED).count()
    
    # Count favorites
    total_favorites = db.query(Favorite).count()
    
    # Count notifications
    total_notifications = db.query(NotifyRequest).count()
    active_notifications = db.query(NotifyRequest).filter(NotifyRequest.status == "active").count()
    
    return {
        "users": {
            "total": total_users,
            "admins": admin_users,
            "regular": regular_users
        },
        "books": {
            "total": total_books,
            "active": active_books,
            "archived": archived_books
        },
        "copies": {
            "total": total_copies,
            "available": available_copies,
            "borrowed": borrowed_copies,
            "archived": archived_copies
        },
        "loans": {
            "total": total_loans,
            "active": active_loans,
            "returned": returned_loans
        },
        "favorites": {
            "total": total_favorites
        },
        "notifications": {
            "total": total_notifications,
            "active": active_notifications
        }
    }