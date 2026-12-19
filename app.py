import streamlit as st
import matplotlib.pyplot as plt
from pattern import PAPER, skirt_panel, make_pdf

st.set_page_config(page_title="Custom Skirt Pattern", page_icon="🧵", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1.5rem; max-width: 1200px;}
@media (max-width: 640px) {.block-container {padding: 1rem 0.8rem;}}
</style>
""", unsafe_allow_html=True)

# ---------- remembered values (stored in inches by default) ----------
DEFAULTS = dict(waist=31.0, length=20.0, ease=4.0, flare=7.0, elastic=0.5, extra=4.0)
for key, val in DEFAULTS.items():
    st.session_state.setdefault(key, val)
st.session_state.setdefault("unit", "inches")


def convert_units():
    """Runs when the unit radio changes: convert the typed numbers."""
    factor = 2.54 if st.session_state.unit == "cm" else 1 / 2.54
    for key in DEFAULTS:
        st.session_state[key] = round(st.session_state[key] * factor, 2)


# ---------- header ----------
st.title("🧵 Custom A-line Skirt Pattern")
st.caption("Enter your measurements, download a print-ready PDF.")

left, right = st.columns([1, 1.3], gap="large")

# ---------- left: inputs ----------
with left:
    with st.container(border=True):
        st.subheader("1. Your measurements")
        unit = st.radio("Units", ["inches", "cm"], key="unit",
                        horizontal=True, on_change=convert_units)
        panels = st.radio("Panels", [2, 4], horizontal=True,
                          format_func=lambda n: "2 (front + back)" if n == 2 else "4 panels")

        inch = unit == "inches"
        k = 2.54 if inch else 1.0      # multiply by k to get cm
        u = "in" if inch else "cm"
        step = 0.25 if inch else 0.5

        a, b = st.columns(2)
        a.number_input(f"Waist ({u})", key="waist", min_value=0.0, step=step)
        b.number_input(f"Skirt length ({u})", key="length", min_value=0.0, step=step)
        a.number_input(f"Total ease ({u})", key="ease", min_value=0.0, step=step,
                       help="Extra width so the skirt goes over your hips.")
        b.number_input(f"Flare per side ({u})", key="flare", min_value=0.0, step=step,
                       help="How far each side slants outward at the hem.")

    with st.container(border=True):
        st.subheader("2. Finishing")
        a, b = st.columns(2)
        a.number_input(f"Elastic width ({u})", key="elastic", min_value=0.0, step=step / 2)
        b.number_input(f"Extra length: casing + hem ({u})", key="extra",
                       min_value=0.0, step=step,
                       help="Added to the skirt length. The elastic casing is taken out of this, the rest becomes the double-fold hem.")

    with st.container(border=True):
        st.subheader("3. Printing")
        paper = st.selectbox("Paper size", list(PAPER), index=0,
                             help="A4 prints in several tiles you tape together. A0 prints in one sheet at a print shop.")

# ---------- calculations (everything in cm from here) ----------
s = st.session_state
waist, length, ease, flare = s.waist * k, s.length * k, s.ease * k, s.flare * k
elastic, extra = s.elastic * k, s.extra * k

casing_room = 0.635                  # 0.25 in so the elastic slides
top_allow = elastic + casing_room    # single fold
hem_allow = extra - top_allow        # remainder = double-fold hem

with right:
    if waist <= 0 or length <= 0:
        st.error("Waist and length must be greater than 0.")
        st.stop()
    if hem_allow <= 0:
        st.error("Extra length is too small for the elastic casing. Increase it.")
        st.stop()

    stitch, cut, top = skirt_panel(waist, length, ease, flare, top_allow, hem_allow, panels)
    _, miny, _, maxy = cut.bounds

    m1, m2, m3 = st.columns(3)
    m1.metric("Top edge", f"{top / k:.1f} {u}")
    m2.metric("Hem edge", f"{(top + 2 * flare) / k:.1f} {u}")
    m3.metric("Cut height", f"{(maxy - miny) / k:.1f} {u}")

    tab_prev, tab_print, tab_sew = st.tabs(["Preview", "Download", "Sewing notes"])

    with tab_prev:
        fig, ax = plt.subplots(figsize=(5, 5))
        sx, sy = zip(*(stitch + [stitch[0]]))
        ax.plot(sx, sy, "--", label="finished skirt")
        cx_, cy_ = cut.exterior.xy
        ax.plot(cx_, cy_, label="cutting line")
        ax.invert_yaxis()
        ax.set_aspect("equal")
        ax.set_xlabel("cm")
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.3), ncol=2)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

    with tab_print:
        info = [f"Waist {waist:.1f} cm, ease {ease:.1f} cm, length {length:.1f} cm, flare {flare:.1f} cm/side",
                f"Top: fold down {top_allow:.1f} cm once for {elastic:.1f} cm elastic.",
                f"Hem: {hem_allow:.1f} cm allowance, double fold = {hem_allow / 2:.1f} cm finished hem."]
        pdf, pages = make_pdf(stitch, cut, paper, info, top, panels)
        st.write(f"**{pages}** pattern page(s) + 1 instruction page on {paper}.")
        st.download_button("⬇️ Download pattern PDF", pdf, "skirt_pattern.pdf",
                           "application/pdf", use_container_width=True, type="primary")
        st.warning("Print at 100% (Actual size) and check the 10 cm square on page 1.")

    with tab_sew:
        st.markdown(f"""
1. Cut **{panels}** panels, with the grain line parallel to the fabric's straight grain.
2. Sew the side seams, right sides together, along the dashed line (no seam allowance on the sides).
3. Fold the top down **{top_allow / k:.2f} {u}** once to make the casing for {s.elastic} {u} elastic. Stitch it, leaving a gap.
4. Cut elastic about **{(waist - 3) / k:.0f} {u}**, thread it through, join the ends and close the gap.
5. Turn the hem up twice, **{hem_allow / 2 / k:.2f} {u}** each time, and stitch.
        """)