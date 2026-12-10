
from io import BytesIO
from datetime import datetime
from uuid import uuid4
from xml.sax.saxutils import escape

from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer,
    Table, TableStyle
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4


def generate_quotation(
    agency_name,
    customer_name,
    destination,
    days,
    travellers,
    base_cost,
    margin,
    itinerary,
    terms
):
    buffer = BytesIO()

    navy = colors.HexColor("#102135")
    teal = colors.HexColor("#0d9488")
    light = colors.HexColor("#f1f5f9")

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    styles["Title"].textColor = navy
    styles["Heading1"].textColor = navy
    styles["Heading2"].textColor = teal
    styles["BodyText"].leading = 16

    story = []

    quote_id = (
        f"TIQ-{datetime.now().strftime('%Y%m%d')}-"
        f"{uuid4().hex[:8].upper()}"
    )

    profit = round(base_cost * margin / 100, 2)
    total = round(base_cost + profit, 2)

    def clean(value):
        return escape(str(value)).replace("\n", "<br/>")

    def para(value, style="BodyText"):
        return Paragraph(clean(value), styles[style])

    story.append(para(agency_name, "Title"))
    story.append(para("PERSONALISED TRAVEL QUOTATION"))
    story.append(Spacer(1, 20))

    details = [
        ["Quotation ID", quote_id],
        ["Date", datetime.now().strftime("%d %B %Y")],
        ["Prepared for", customer_name],
        ["Destination", destination],
        ["Duration", f"{days} days"],
        ["Travellers", str(travellers)]
    ]

    details_table = Table(
        [[para(v) for v in row] for row in details],
        colWidths=[140, 375]
    )

    details_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), light),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("LINEBELOW", (0, 0), (-1, -1),
         0.5, colors.lightgrey)
    ]))

    story.append(details_table)
    story.append(Spacer(1, 25))

    story.append(para("Package Pricing", "Heading1"))

    pricing = [
        ["Description", "Amount"],
        ["Total package price", f"INR {total:,.2f}"],
        ["Price per traveller",
         f"INR {total / travellers:,.2f}"]
    ]

    pricing_table = Table(
        pricing,
        colWidths=[335, 180]
    )

    pricing_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), teal),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BACKGROUND", (0, 1), (-1, -1), light),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12)
    ]))

    story.append(pricing_table)
    story.append(Spacer(1, 25))

    story.append(para("Travel Itinerary", "Heading1"))

    for line in itinerary.splitlines():
        line = line.strip()

        if not line or line == "---":
            continue

        if line.startswith("#"):
            story.append(
                para(line.lstrip("#").strip(), "Heading2")
            )
        else:
            line = line.replace("**", "")
            line = line.replace("₹", "INR ")
            story.append(para(line))

        story.append(Spacer(1, 5))

    story.append(Spacer(1, 20))
    story.append(para("Terms & Conditions", "Heading1"))

    for line in terms.splitlines():
        if line.strip():
            story.append(para(line))
            story.append(Spacer(1, 5))

    story.append(Spacer(1, 20))
    story.append(para(
        "Prices are subject to availability and final "
        "confirmation. This quotation is not a confirmed booking."
    ))

    def footer(canvas, document):
        canvas.setStrokeColor(teal)
        canvas.line(40, 35, A4[0] - 40, 35)
        canvas.setFont("Helvetica", 9)
        canvas.setFillColor(navy)
        canvas.drawString(40, 22, "Generated with TravelIQ")
        canvas.drawRightString(
            A4[0] - 40, 22,
            f"Page {document.page}"
        )

    doc.build(
        story,
        onFirstPage=footer,
        onLaterPages=footer
    )

    buffer.seek(0)
    return buffer


if __name__ == "__main__":
    pdf = generate_quotation(
        agency_name="TravelIQ Holidays",
        customer_name="Demo Customer",
        destination="Shillong",
        days=5,
        travellers=2,
        base_cost=40000,
        margin=12.5,
        itinerary="""
# Day 1: Arrival in Shillong
Hotel check-in and local sightseeing.

# Day 2: Cherrapunji
Explore waterfalls and scenic viewpoints.

# Day 3: Dawki
River sightseeing and local exploration.

# Day 4: Shillong
Shopping and leisure activities.

# Day 5: Departure
Hotel checkout and return transfer.
""",
        terms="""
1. Booking is subject to availability.
2. Payment terms will be confirmed by the agency.
3. Cancellation charges may apply.
4. Personal expenses are excluded.
"""
    )

    with open("sample_quotation.pdf", "wb") as file:
        file.write(pdf.getvalue())

    print("Quotation PDF generated successfully!")
