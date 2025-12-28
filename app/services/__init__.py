# Make services a package
from app.services.loan_service import LoanService
from app.services.book_service import BookService

__all__ = ["LoanService", "BookService"]