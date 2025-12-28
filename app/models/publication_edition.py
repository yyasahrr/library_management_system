from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.db.base import Base

class PublicationEdition(Base):
    __tablename__ = "publication_editions"
    
    id = Column(Integer, primary_key=True, index=True)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False)
    publication_year = Column(Integer, nullable=False)
    publisher = Column(String)
    edition_label = Column(String)
    isbn = Column(String, unique=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    book = relationship("Book")
    copies = relationship("Copy", back_populates="publication_edition")