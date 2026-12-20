from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator

from pattern import PAPER, skirt_panel, make_pdf

app = FastAPI(title="Custom Skirt Pattern")
STATIC_DIR = Path(__file__).parent / "static"
CASING_ROOM = 0.25  # inches, so the elastic slides


class SkirtInput(BaseModel):
    """FastAPI checks every request against this. Bad input returns a 422 error."""
    waist: float = Field(31.0, gt=10, le=100)
    length: float = Field(20.0, gt=5, le=60)
    ease: float = Field(4.0, ge=0, le=30)
    flare: float = Field(7.0, ge=0, le=40)
    elastic: float = Field(0.5, ge=0, le=4)
    extra: float = Field(4.0, ge=0, le=20)
    panels: Literal[2, 4] = 2
    paper: str = "A4"

    @model_validator(mode="after")
    def check(self):
        if self.paper not in PAPER:
            raise ValueError(f"Paper must be one of {list(PAPER)}")
        if self.extra - (self.elastic + CASING_ROOM) <= 0:
            raise ValueError("Extra length is too small for the elastic casing.")
        return self


def build(p: SkirtInput):
    top_allow = p.elastic + CASING_ROOM          # single fold
    hem_allow = p.extra - top_allow              # remainder = double-fold hem
    stitch, cut, top = skirt_panel(p.waist, p.length, p.ease, p.flare,
                                   top_allow, hem_allow, p.panels)
    return stitch, cut, top, top_allow, hem_allow


@app.post("/api/preview")
def preview(p: SkirtInput):
    stitch, cut, top, top_allow, hem_allow = build(p)
    _, miny, _, maxy = cut.bounds
    return {
        "top": top,
        "hem": top + 2 * p.flare,
        "cut_height": maxy - miny,
        "top_allow": top_allow,
        "hem_allow": hem_allow,
        "stitch": [list(pt) for pt in stitch],
        "cut": [list(pt) for pt in list(cut.exterior.coords)[:-1]],
    }


@app.post("/api/pdf")
def pdf(p: SkirtInput):
    stitch, cut, top, top_allow, hem_allow = build(p)
    info = [f"Waist {p.waist:.2f} in, ease {p.ease:.2f} in, length {p.length:.2f} in, flare {p.flare:.2f} in/side",
            f"Top: fold down {top_allow:.2f} in once for {p.elastic:.2f} in elastic.",
            f"Hem: {hem_allow:.2f} in allowance, double fold = {hem_allow / 2:.2f} in finished hem."]
    try:
        data, pages = make_pdf(stitch, cut, p.paper, info, top, p.panels)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return Response(content=data, media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="skirt_pattern.pdf"',
                             "X-Pages": str(pages)})


@app.get("/api/papers")
def papers():
    return list(PAPER)


@app.get("/")
def home():
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
