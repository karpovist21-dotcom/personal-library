from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field

# Схемы для отзывов
class ReviewCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: str

class ReviewOut(BaseModel):
    rating: int
    comment: str

    class Config:
        from_attributes = True

# Схемы для книг
class BookBase(BaseModel):
    title: str = Field(..., min_length=1)
    author: str = Field(..., min_length=1)
    description: Optional[str] = None

class BookCreate(BookBase):
    category_id: Optional[int] = None

# Схема редактирования 
class BookUpdate(BaseModel):
    title: str
    author: str
    description: Optional[str] = ""
    rating: Optional[int] = None
    comment: Optional[str] = ""

class BookOut(BookBase):
    id: int
    avg_rating: float
    reviews: List[ReviewOut] = []
    cover_path: Optional[str] = None
    pdf_path: Optional[str] = None

    class Config:
        from_attributes = True


class HighlightCreate(BaseModel):
    text: str

    class Config:
        from_attributes = True