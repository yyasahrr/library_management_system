from pydantic import BaseModel
from typing import Optional, List  # لیست رو اضافه کن
from datetime import datetime
from app.models.loan import LoanStatus

# Base
class LoanBase(BaseModel):
    due_date: datetime
    status: LoanStatus

# Create
class BorrowRequest(BaseModel):
    publication_edition_id: Optional[int] = None

class BorrowResponse(BaseModel):
    loan_id: int
    copy: dict
    borrowed_at: datetime
    due_date: datetime
    renew_count: int
    status: LoanStatus

class RenewResponse(BaseModel):
    loan_id: int
    due_date: datetime
    renew_count: int
    status: LoanStatus

class ReturnResponse(BaseModel):
    loan_id: int
    returned_at: datetime
    status: LoanStatus
    copy_status: str
    notify_triggered: bool

# List Item
class LoanBookInfo(BaseModel):
    id: int
    title: str

class LoanEditionInfo(BaseModel):
    id: int
    publication_year: int

class LoanCopyInfo(BaseModel):
    id: int
    inventory_code: str

class LoanListItem(BaseModel):
    loan_id: int
    status: LoanStatus
    borrowed_at: datetime
    due_date: datetime
    renew_count: int
    book: LoanBookInfo
    edition: LoanEditionInfo
    copy: LoanCopyInfo

class LoanListResponse(BaseModel):
    items: List[LoanListItem]  # اینجا List استفاده شده
    page: int
    size: int
    total: int