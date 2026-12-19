# 🧵 Custom Skirt Pattern Generator

Sewing patterns usually come in standard sizes (XS, S, M, L), but nobody's body is a standard size. This web app takes **your own measurements** and gives you a **print-ready PDF pattern** for a 2-panel or 4-panel A-line skirt.

**🔗 Live app:** https://skirt-pattern-1.onrender.com/

> The app runs on a free server, so the first load can take about a minute to wake up.

![Preview](docs/screenshot.png)

## How it works

Each skirt panel is a trapezoid:

| Value | Formula | Example (waist 31 in) |
|---|---|---|
| Top edge | (waist + ease) ÷ panels | (31 + 4) ÷ 2 = **17.5 in** |
| Hem edge | top edge + 2 × flare per side | 17.5 + 14 = **31.5 in** |
| Cut height | skirt length + extra for casing and hem | 20 + 4 = **24 in** |

- The top is folded down **once** to make a casing for elastic.
- The hem is a **double fold**, so its allowance is 2 × the finished hem depth.
- The side seams have no allowance (the cutting line sits on the sewing line).

## Features

- Inputs in inches: waist, length, ease, flare, elastic width, extra length
- 2-panel (front and back) or 4-panel skirts
- Live preview that updates as you type
- PDF in A4, US Letter, A3, A2, A1 or A0
- Large pieces are split into tiles with overlap and corner marks, so you can tape them together
- A 4-inch square on page 1 to check your printer's scale
- Grain line, cutting line (solid) and finished line (dashed)
- Responsive layout with light and dark mode

## Tech stack

| Tool | What it does |
|---|---|
| [FastAPI](https://fastapi.tiangolo.com/) | Web framework and API, with automatic input validation |
| [Uvicorn](https://www.uvicorn.org/) | Server that runs FastAPI |
| [Shapely](https://shapely.readthedocs.io/) | Geometry for the cutting line and allowances |
| [ReportLab](https://www.reportlab.com/) | Generates the PDF at real size, tiled across pages |
| HTML, CSS, JavaScript | Plain front end with an SVG preview, no framework |
| [Render](https://render.com/) | Free hosting, deployed from GitHub |

## Project structure

```
skirt-pattern/
├── main.py            # FastAPI server and API routes
├── pattern.py         # Pattern maths and PDF generation (no web code)
├── requirements.txt
└── static/
    ├── index.html
    ├── style.css
    └── app.js
```

The maths and PDF code in `pattern.py` is separate from the web layer, so new patterns can be added as new functions.

## Run it locally

```bash
git clone https://github.com/Divyasu/skirt-pattern.git
cd skirt-pattern

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

uvicorn main:app --reload
```

Open http://127.0.0.1:8000. Interactive API docs are at http://127.0.0.1:8000/docs.

## API

| Method | Route | Purpose |
|---|---|---|
| POST | `/api/preview` | Returns the dimensions and the shapes for the preview |
| POST | `/api/pdf` | Returns the PDF file |
| GET | `/api/papers` | Lists the supported paper sizes |

Example request body:

```json
{
  "waist": 31, "length": 20, "ease": 4, "flare": 7,
  "elastic": 0.5, "extra": 4, "panels": 2, "paper": "A4"
}
```

## Printing tips

1. Print at **100% / Actual size**. Do not choose "Fit to page".
2. Measure the 4-inch square on page 1. If it is not exactly 4 in, check your printer settings.
3. Tape the tiles together, matching the corner marks.
4. Or take the A0 version to a print shop, where it prints on a single sheet.

## Deploy on Render (free)

1. Push this repo to GitHub.
2. On Render, choose **New → Web Service** and connect the repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Pick the free instance type and deploy.

## Roadmap

- [ ] Waist curve and waistband piece for non-elastic skirts
- [ ] Circle skirt
- [ ] Trousers
- [ ] Custom paper size
- [ ] "How to measure" guide

## Author

Built by **Divya Sundaram**. I bought a sewing machine two years ago and I'm still learning to sew, and this project turns the maths I was doing by hand into a tool anyone can use.

[LinkedIn](https://linkedin.com/in/divya-sundaram) · [GitHub](https://github.com/Divyasu)
