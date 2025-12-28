# Import all models for easier access
from app.models.user import User, UserRole
from app.models.book import Book
from app.models.publication_edition import PublicationEdition
from app.models.copy import Copy, CopyStatus
from app.models.loan import Loan, LoanStatus
from app.models.favorite import Favorite
from app.models.notify_request import NotifyRequest, NotifyStatus

__all__ = [
    "User", "UserRole",
    "Book",
    "PublicationEdition",
    "Copy", "CopyStatus",
    "Loan", "LoanStatus",
    "Favorite",
    "NotifyRequest", "NotifyStatus"
]