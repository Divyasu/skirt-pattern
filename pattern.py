import io, math
from shapely.geometry import Polygon
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm

PAPER = {"A4": (21.0, 29.7), "A3": (29.7, 42.0), "A2": (42.0, 59.4),
         "A1": (59.4, 84.1), "A0": (84.1, 118.9)}


def skirt_panel(waist, length, ease, flare, top_allow, hem_allow, panels):
    """Returns the finished shape, the cutting shape and the finished top width."""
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
    margin, overlap = 1.0, 1.0
    uw, uh = pw - 2 * margin, ph - 2 * margin
    minx, miny, maxx, maxy = cut.bounds
    stepx, stepy = uw - overlap, uh - overlap
    cols = max(1, math.ceil((maxx - minx - overlap) / stepx))
    rows = max(1, math.ceil((maxy - miny - overlap) / stepy))

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(pw * cm, ph * cm))

    # Page 1: instructions and 10 cm scale check
    c.scale(cm, cm)
    c.setFont("Helvetica-Bold", 0.8)
    c.drawString(2, ph - 2, f"A-line skirt pattern (1 panel, cut {panels})")
    c.setFont("Helvetica", 0.5)
    lines = info + [f"Paper: {paper} | Pattern pages: {rows * cols}",
                    "Print at 100% / 'Actual size'. Do NOT 'fit to page'.",
                    "Check the square below measures exactly 10 cm."]
    for i, line in enumerate(lines):
        c.drawString(2, ph - 3.2 - i * 0.8, line)
    c.setLineWidth(0.05)
    c.rect(2, 3, 10, 10)
    c.drawString(2, 2.3, "10 cm x 10 cm")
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
            c.scale(cm, cm)
            c.saveState()
            clip = c.beginPath()
            clip.rect(margin, margin, uw, uh)
            c.clipPath(clip, stroke=0, fill=0)

            c.setLineWidth(0.06)
            draw_poly([P(x, y, ox, oy) for x, y in list(cut.exterior.coords)[:-1]])

            c.setDash(0.3, 0.2)
            c.setLineWidth(0.03)
            draw_poly([P(x, y, ox, oy) for x, y in stitch])
            c.setDash()

            cx = top / 2
            c.line(*P(cx, 3, ox, oy), *P(cx, stitch[2][1] - 3, ox, oy))
            c.setFont("Helvetica", 0.6)
            c.drawString(*P(cx + 0.5, stitch[2][1] / 2, ox, oy), f"GRAIN  |  CUT {panels}")
            c.restoreState()

            c.setFont("Helvetica", 0.4)
            c.drawString(margin, 0.4, f"Row {r + 1}, Column {chr(65 + col)}")
            for mx, my in [(margin, margin), (pw - margin, margin),
                           (margin, ph - margin), (pw - margin, ph - margin)]:
                c.line(mx - 0.3, my, mx + 0.3, my)
                c.line(mx, my - 0.3, mx, my + 0.3)
            c.showPage()

    c.save()
    return buf.getvalue(), rows * cols