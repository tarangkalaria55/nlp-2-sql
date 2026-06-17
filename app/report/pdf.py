import re

from fpdf import FPDF


def build_executive_pdf(columns: list, rows: list) -> bytes:
    pdf = FPDF()
    pdf.add_page()

    pdf.set_fill_color(33, 37, 41)
    pdf.rect(10, 10, 190, 32, style="F")
    pdf.set_text_color(255, 255, 255)

    pdf.set_font("Helvetica", "B", 16)
    pdf.set_xy(15, 14)
    pdf.cell(0, 8, "NORTHWIND TRADERS", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(173, 181, 189)
    pdf.set_xy(15, 22)
    pdf.cell(
        0,
        6,
        "Automated Business Intelligence & Operational Ledger",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.set_font("Helvetica", "I", 8)
    pdf.set_xy(140, 15)
    pdf.cell(
        55,
        5,
        "Document Classification: CONFIDENTIAL",
        align="R",
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.set_xy(140, 20)
    pdf.cell(
        55,
        5,
        "Generated: Real-time Live Vector",
        align="R",
        new_x="LMARGIN",
        new_y="NEXT",
    )

    pdf.set_xy(10, 52)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(33, 37, 41)
    pdf.cell(0, 6, "Extract Ledger Analysis Results", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(52, 58, 64)
    pdf.set_text_color(255, 255, 255)

    col_width = 190 / max(len(columns), 1)
    for col in columns:
        clean_header = re.sub(r"(?<!^)(?=[A-Z])", " ", col.split(".")[-1]).title()
        pdf.cell(col_width, 8, clean_header, border=1, fill=True, align="C")
    pdf.ln()

    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(33, 37, 41)
    for idx, row in enumerate(rows[:150]):
        if idx % 2 == 0:
            pdf.set_fill_color(255, 255, 255)
        else:
            pdf.set_fill_color(248, 249, 250)
        for cell in row:
            pdf.cell(col_width, 6, str(cell)[:22], border=1, fill=True, align="L")
        pdf.ln()

    return bytes(pdf.output())
