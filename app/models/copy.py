from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.db.base import Base
import enum

class CopyStatus(str, enum.Enum):
    AVAILABLE = "available"
    BORROWED = "borrowed"
    ARCHIVED = "archived"

class Copy(Base):
    __tablename__ = "copies"
    
    id = Column(Integer, primary_key=True, index=True)
    publication_edition_id = Column(Integer, ForeignKey("publication_editions.id"), nullable=False)
    inventory_code = Column(String, unique=True, nullable=False)
    status = Column(Enum(CopyStatus), default=CopyStatus.AVAILABLE, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    publication_edition = relationship("PublicationEdition", back_populates="copies")
    loans = relationship("Loan", back_populates="copy")