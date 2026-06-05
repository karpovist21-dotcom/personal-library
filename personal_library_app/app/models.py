from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)

    books = relationship("Book", back_populates="category")


class Book(Base):
    __tablename__ = "books"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    author = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)

    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)

    category = relationship("Category", back_populates="books")
    reviews = relationship("Review", back_populates="book", cascade="all, delete-orphan")
    media_files = relationship("Media", back_populates="book", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="book")
    highlights = relationship("Highlight", back_populates="book", cascade="all, delete-orphan")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    rating = Column(Integer, nullable=False)
    comment = Column(Text, nullable=False)
    created_date = Column(DateTime, default=datetime.utcnow)

    book_id = Column(Integer, ForeignKey("books.id", ondelete="CASCADE"))

    book = relationship("Book", back_populates="reviews")


class Media(Base):
    __tablename__ = "media"

    id = Column(Integer, primary_key=True, index=True)
    file_path = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)

    book_id = Column(Integer, ForeignKey("books.id", ondelete="CASCADE"))

    book = relationship("Book", back_populates="media_files")


class Highlight(Base):
    __tablename__ = "highlights"

    id = Column(Integer, primary_key=True, index=True)
    text = Column(Text, nullable=False)

    book_id = Column(Integer, ForeignKey("books.id", ondelete="CASCADE"))

    book = relationship("Book", back_populates="highlights")


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)

    format = Column(String(10), default="csv")
    generated_at = Column(DateTime, default=datetime.utcnow)
    file_path = Column(String(255), nullable=False)

    book_id = Column(Integer, ForeignKey("books.id", ondelete="SET NULL"), nullable=True)

    book = relationship("Book", back_populates="reports")