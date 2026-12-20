import io, math
from shapely.geometry import Polygon
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch

# Paper sizes in inches (width, height)
PAPER = {"A4": (8.27, 11.69), "US Letter": (8.5, 11.0), "A3": (11.69, 16.54),
         "A2": (16.54, 23.39), "A1": (23.39, 33.11), "A0": (33.11, 46.81)}


def skirt_panel(waist, length, ease, flare, top_allow, hem_allow, panels):
    """All values in inches. Returns finished shape, cutting shape, finished top width."""
    top = (waist + ease) / panels
    slope = flare / length
    stitch = [(0, 0), (top, 0), (top + flare, length), (-flare, length)]
    y0, y1 = -top_allow, length + hem_allow
    cut = Polygon([(-slope * y0, y0), (top + slope * y0, y0),
                   (top + flare + slope * hem_allow, y1),
                   (-flare - slope * hem_allow, y1)])
    return stitch, cut, top


def make_pdf(stitch, cut, paper, info, top, panels):
    pw, ph = PAPER[paper]
    margin, overlap = 0.4, 0.4
    uw, uh = pw - 2 * margin, ph - 2 * margin
    minx, miny, maxx, maxy = cut.bounds
    stepx, stepy = uw - overlap, uh - overlap
    cols = max(1, math.ceil((maxx - minx - overlap) / stepx))
    rows = max(1, math.ceil((maxy - miny - overlap) / stepy))
    if rows * cols > 100:
        raise ValueError(
            f"These measurements would need {rows * cols} pattern pages. "
            "Please check the length and flare, or choose a larger paper size."
        )

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(pw * inch, ph * inch))

    # Page 1: instructions and 4 inch scale check (drawing units are inches)
    c.scale(inch, inch)
    c.setFont("Helvetica-Bold", 0.3)
    c.drawString(0.8, ph - 0.8, f"A-line skirt pattern (1 panel, cut {panels})")
    c.setFont("Helvetica", 0.17)
    lines = info + [f"Paper: {paper} | Pattern pages: {rows * cols}",
                    "Print at 100% / 'Actual size'. Do NOT 'fit to page'.",
                    "Check the square below measures exactly 4 inches."]
    for i, line in enumerate(lines):
        c.drawString(0.8, ph - 1.3 - i * 0.3, line)
    c.setLineWidth(0.02)
    c.rect(0.8, 1.2, 4, 4)
    c.drawString(0.8, 0.9, "4 in x 4 in")
    c.showPage()

    def P(x, y, ox, oy):
        return margin + (x - ox), ph - margin - (y - oy)

    def draw_poly(points):
        path = c.beginPath()
        path.moveTo(*points[0])
        for q in points[1:]:
            path.lineTo(*q)
        path.close()
        c.drawPath(path, stroke=1, fill=0)

    for r in range(rows):
        for col in range(cols):
            ox, oy = minx + col * stepx, miny + r * stepy
            c.scale(inch, inch)
            c.saveState()
            clip = c.beginPath()
            clip.rect(margin, margin, uw, uh)
            c.clipPath(clip, stroke=0, fill=0)

            c.setLineWidth(0.025)
            draw_poly([P(x, y, ox, oy) for x, y in list(cut.exterior.coords)[:-1]])

            c.setDash(0.12, 0.08)
            c.setLineWidth(0.012)
            draw_poly([P(x, y, ox, oy) for x, y in stitch])
            c.setDash()

            cx = top / 2
            c.line(*P(cx, 1.2, ox, oy), *P(cx, stitch[2][1] - 1.2, ox, oy))
            c.setFont("Helvetica", 0.22)
            c.drawString(*P(cx + 0.2, stitch[2][1] / 2, ox, oy), f"GRAIN  |  CUT {panels}")
            c.restoreState()

            c.setFont("Helvetica", 0.15)
            c.drawString(margin, 0.15, f"Row {r + 1}, Column {chr(65 + col)}")
            for mx, my in [(margin, margin), (pw - margin, margin),
                           (margin, ph - margin), (pw - margin, ph - margin)]:
                c.line(mx - 0.12, my, mx + 0.12, my)
                c.line(mx, my - 0.12, mx, my + 0.12)
            c.showPage()

    c.save()
    return buf.getvalue(), rows * cols