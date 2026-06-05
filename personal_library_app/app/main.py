import os
import csv
from typing import List
from datetime import datetime


from .report_service import create_book_pdf_report



from fastapi import (
    FastAPI,
    Depends,
    UploadFile,
    File,
    Form,
    HTTPException,
    Request
)
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy.orm import Session
from sqlalchemy import func

import fitz  # PyMuPDF

from . import models, schemas
from .database import engine, get_db

# Создание таблиц
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Личная библиотека")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
templates_path = os.path.join(CURRENT_DIR, "templates")
static_path = os.path.join(CURRENT_DIR, "static")

app.mount("/static", StaticFiles(directory=static_path), name="static")

templates = Jinja2Templates(directory=templates_path)


# -----------------------------
# Страницы
# -----------------------------

@app.get("/", response_class=HTMLResponse)
async def index_page(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request
        }
    )


@app.get("/highlights", response_class=HTMLResponse)
async def highlights_page(request: Request):
    return templates.TemplateResponse(
        "highlights.html",
        {
            "request": request
        }
    )


# -----------------------------
# Книги
# -----------------------------

@app.get("/api/books")
def get_all_books(db: Session = Depends(get_db)):
    books = db.query(models.Book).all()

    result = []

    for book in books:

        avg_rating = (
            db.query(func.avg(models.Review.rating))
            .filter(models.Review.book_id == book.id)
            .scalar()
        )

        reviews = (
            db.query(models.Review)
            .filter(models.Review.book_id == book.id)
            .all()
        )

        cover = (
            db.query(models.Media)
            .filter(
                models.Media.book_id == book.id,
                models.Media.file_type == "image"
            )
            .first()
        )

        pdf = (
            db.query(models.Media)
            .filter(
                models.Media.book_id == book.id,
                models.Media.file_type == "pdf"
            )
            .first()
        )

        result.append(
            {
                "id": book.id,
                "title": book.title,
                "author": book.author,
                "description": book.description,
                "avg_rating": round(avg_rating, 1) if avg_rating else 0,
                "reviews": [
                    {
                        "rating": r.rating,
                        "comment": r.comment
                    }
                    for r in reviews
                ],
                "cover_path": cover.file_path if cover else None,
                "pdf_path": pdf.file_path if pdf else None
            }
        )

    return result

@app.delete("/api/books/{book_id}")
def delete_book(book_id: int, db: Session = Depends(get_db)):
    db_book = db.query(models.Book).filter(models.Book.id == book_id).first()
    if not db_book:
        raise HTTPException(status_code=404, detail="Книга не найдена")
    
    # Удаляем связанные файлы (опционально, но полезно для чистоты)
    media_files = db.query(models.Media).filter(models.Media.book_id == book_id).all()
    for media in media_files:
        if os.path.exists(media.file_path):
            os.remove(media.file_path)
    
    db.delete(db_book)
    db.commit()
    return {"status": "deleted"}


@app.post("/api/books")
async def add_book(
    title: str = Form(...),
    author: str = Form(...),
    description: str = Form(None),
    rating: int = Form(None),
    comment: str = Form(None),
    cover: UploadFile = File(None),
    pdf: UploadFile = File(None),
    db: Session = Depends(get_db)
):
    db_book = models.Book(
        title=title,
        author=author,
        description=description
    )

    db.add(db_book)
    db.commit()
    db.refresh(db_book)

    # отзыв
    if rating:
        db.add(
            models.Review(
                rating=rating,
                comment=comment or "",
                book_id=db_book.id
            )
        )

    # обложка
    if cover and cover.filename:

        ext = os.path.splitext(cover.filename)[1]

        path = f"static/covers/cover_{db_book.id}{ext}"

        os.makedirs(
            os.path.join(static_path, "covers"),
            exist_ok=True
        )

        with open(
            os.path.join(
                static_path,
                f"covers/cover_{db_book.id}{ext}"
            ),
            "wb"
        ) as f:
            f.write(await cover.read())

        db.add(
            models.Media(
                file_path=path,
                file_type="image",
                book_id=db_book.id
            )
        )

    # PDF
    if pdf and pdf.filename:

        path = f"static/pdfs/doc_{db_book.id}.pdf"

        os.makedirs(
            os.path.join(static_path, "pdfs"),
            exist_ok=True
        )

        content = await pdf.read()

        try:
            with fitz.open(
                stream=content,
                filetype="pdf"
            ) as doc:

                for page in doc:

                    annotations = page.annots()

                    if not annotations:
                        continue

                    for annot in annotations:

                        if annot.type[0] in [8, 9, 10, 11]:

                            text = page.get_textbox(annot.rect).strip()
                            print(f"Найдено выделение: {text}")

                            if text:

                             db.add(models.Highlight(text=text, book_id=db_book.id))   

        except Exception:
            pass

        with open(
            os.path.join(
                static_path,
                f"pdfs/doc_{db_book.id}.pdf"
            ),
            "wb"
        ) as f:
            f.write(content)

        db.add(
            models.Media(
                file_path=path,
                file_type="pdf",
                book_id=db_book.id
            )
        )

    db.commit()

    return {
        "status": "success"
    }


@app.put("/api/books/{book_id}")
async def update_book(
    book_id: int,
    book_data: schemas.BookUpdate,
    db: Session = Depends(get_db)
):
    db_book = db.query(models.Book).filter(models.Book.id == book_id).first()
    if not db_book:
        raise HTTPException(status_code=404, detail="Книга не найдена")

    db_book.title = book_data.title
    db_book.author = book_data.author
    db_book.description = book_data.description

    if book_data.rating is not None:
        db_review = db.query(models.Review).filter(models.Review.book_id == book_id).first()
        if db_review:
            # Обновляем старый отзыв
            db_review.rating = book_data.rating
            db_review.comment = book_data.comment # <-- Убедитесь, что эта строка есть
        else:
            # Создаем новый отзыв
            new_review = models.Review(
                rating=book_data.rating,
                comment=book_data.comment,
                book_id=book_id
            )
            db.add(new_review)

    db.commit()
    return {"status": "updated"}


# -----------------------------
# Отзывы
# -----------------------------

@app.post("/api/books/{book_id}/reviews")
def add_review(
    book_id: int,
    review: schemas.ReviewCreate,
    db: Session = Depends(get_db)
):
    db.add(
        models.Review(
            rating=review.rating,
            comment=review.comment,
            book_id=book_id
        )
    )

    db.commit()

    return {
        "status": "success"
    }


# -----------------------------
# Выделения
# -----------------------------

@app.get("/api/highlights")
def get_highlights(db: Session = Depends(get_db)):
    books = db.query(models.Book).all()
    result = []
    for book in books:
        result.append({
            "id": book.id,
            "title": book.title,
            "author": book.author,
            "highlights_data": [
                {"id": h.id, "text": h.text} # Передаем id для JS
                for h in book.highlights
            ]
        })
    return result


@app.put("/api/highlights/{highlight_id}")
def update_highlight(
    highlight_id: int, 
    data: schemas.HighlightCreate, # или создай отдельную схему HighlightUpdate
    db: Session = Depends(get_db)
):
    db_highlight = db.query(models.Highlight).filter(models.Highlight.id == highlight_id).first()
    if not db_highlight:
        raise HTTPException(status_code=404, detail="Выделение не найдено")
    
    db_highlight.text = data.text
    db.commit()
    return {"status": "updated"}


# -----------------------------
# Отчеты
# -----------------------------

@app.get("/api/reports/generate/{book_id}")
def generate_report(
    book_id: int,
    db: Session = Depends(get_db)
):
    book = (
        db.query(models.Book)
        .filter(models.Book.id == book_id)
        .first()
    )

    if not book:
        raise HTTPException(
            status_code=404,
            detail="Книга не найдена"
        )

    review = (
        db.query(models.Review)
        .filter(models.Review.book_id == book.id)
        .first()
    )

    cover = (
        db.query(models.Media)
        .filter(
            models.Media.book_id == book.id,
            models.Media.file_type == "image"
        )
        .first()
    )

    rating = (
        review.rating
        if review
        else "-"
    )

    comment = (
        review.comment
        if review
        else ""
    )

    highlights = [
        h.text
        for h in book.highlights
    ]

    os.makedirs(
        os.path.join(
            static_path,
            "reports"
        ),
        exist_ok=True
    )

    filename = (
        f"book_{book.id}_report.pdf"
    )

    pdf_path = os.path.join(
        static_path,
        "reports",
        filename
    )

    cover_path = None

    if cover:

        cover_path = os.path.join(
            static_path,
            cover.file_path.replace(
                "static/",
                ""
            )
        )

    create_book_pdf_report(
        output_path=pdf_path,
        book=book,
        rating=rating,
        review=comment,
        cover_path=cover_path,
        highlights=highlights
    )

    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=filename
    )