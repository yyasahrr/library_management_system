from sqlalchemy import Column, Integer, DateTime, ForeignKey, Enum, func
from sqlalchemy.orm import relationship
from sqlalchemy import UniqueConstraint
from app.db.base import Base
import enum

class NotifyStatus(str, enum.Enum):
    ACTIVE = "active"
    SENT = "sent"
    CANCELED = "canceled"

class NotifyRequest(Base):
    __tablename__ = "notify_requests"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False)
    status = Column(Enum(NotifyStatus), default=NotifyStatus.ACTIVE, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    user = relationship("User")
    book = relationship("Book")
    
    __table_args__ = (UniqueConstraint('user_id', 'book_id', name='unique_user_book_notify'),)