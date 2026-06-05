import os
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Image,
    Table,
    TableStyle,
    PageBreak
)


pdfmetrics.registerFont(
    TTFont(
        'Arial',
        r'C:\Windows\Fonts\arial.ttf'
    )
)



def create_book_pdf_report(
    output_path,
    book,
    rating,
    review,
    cover_path,
    highlights
):
    doc = SimpleDocTemplate(output_path)

    styles = getSampleStyleSheet()

    styles["Normal"].fontName = "Arial"
    styles["BodyText"].fontName = "Arial"
    styles["Heading1"].fontName = "Arial"
    styles["Heading2"].fontName = "Arial"

    elements = []

    cover_exists = (
        cover_path
        and os.path.exists(cover_path)
    )

    if cover_exists:

        img = Image(
            cover_path,
            width=5 * cm,
            height=7 * cm
        )

    else:

        img = Paragraph(
            "Обложка отсутствует",
            styles["Normal"]
        )

    info = [
        [
            Paragraph(
                f"<b>Название:</b> {book.title}",
                styles["BodyText"]
            )
        ],
        [
            Paragraph(
                f"<b>Автор:</b> {book.author}",
                styles["BodyText"]
            )
        ],
        [
            Paragraph(
                f"<b>Оценка:</b> {rating}",
                styles["BodyText"]
            )
        ],
        [
            Paragraph(
                f"<b>Отзыв:</b> {review}",
                styles["BodyText"]
            )
        ]
    ]

    table = Table(
        [
            [
                img,
                Table(info)
            ]
        ],
        colWidths=[6 * cm, 10 * cm]
    )

    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP")
            ]
        )
    )

    elements.append(table)

    elements.append(
        Spacer(1, 1 * cm)
    )

    elements.append(
        Paragraph(
            "<b>Важные заметки</b>",
            styles["Heading2"]
        )
    )

    elements.append(
        Spacer(1, 0.5 * cm)
    )

    if highlights:

        for index, text in enumerate(
            highlights,
            start=1
        ):
            elements.append(
                Paragraph(
                    f"{index}. {text}",
                    styles["BodyText"]
                )
            )

            elements.append(
                Spacer(1, 0.2 * cm)
            )

    else:

        elements.append(
            Paragraph(
                "Выделения отсутствуют",
                styles["BodyText"]
            )
        )

    doc.build(elements)