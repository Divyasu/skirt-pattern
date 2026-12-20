const $ = (id) => document.getElementById(id);
const FIELDS = ["waist", "length", "ease", "flare", "elastic", "extra"];
let latestRequest = 0;
let timer;

// ---------- read the form ----------
function readForm() {
  const data = {};
  for (const f of FIELDS) data[f] = parseFloat($(f).value);
  data.panels = parseInt(document.querySelector("input[name=panels]:checked").value);
  data.paper = $("paper").value;
  return data;
}

function hasEmptyField(data) {
  return FIELDS.some((f) => Number.isNaN(data[f]));
}

// ---------- error message ----------
function showError(msg) {
  const el = $("error");
  el.textContent = msg || "";
  el.hidden = !msg;
}

async function errorFrom(res) {
  const body = await res.json().catch(() => null);
  const detail = body && body.detail;
  if (typeof detail === "string") return detail;
  const first = detail && detail[0];
  if (!first) return "Something went wrong.";
  const field = first.loc && first.loc[first.loc.length - 1];
  const msg = first.msg.replace("Value error, ", "");
  return field && field !== "body" ? `${field}: ${msg}` : msg;
}

// ---------- preview ----------
async function updatePreview() {
  const data = readForm();
  if (hasEmptyField(data)) { showError("Please fill in all the measurements."); return; }

  const myRequest = ++latestRequest;
  let res;
  try {
    res = await fetch("/api/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
  } catch {
    if (myRequest === latestRequest) {
      showError("Could not reach the server. It may be waking up, please try again in a moment.");
    }
    return;
  }
  if (myRequest !== latestRequest) return;      // a newer request exists, ignore this one

  if (!res.ok) { showError(await errorFrom(res)); return; }
  showError("");

  const r = await res.json();
  $("m-top").textContent = r.top.toFixed(2) + " in";
  $("m-hem").textContent = r.hem.toFixed(2) + " in";
  $("m-cut").textContent = r.cut_height.toFixed(2) + " in";
  drawSvg(r.stitch, r.cut);
  writeNotes(data, r);
}

function drawSvg(stitch, cut) {
  const xs = cut.map((p) => p[0]);
  const ys = cut.map((p) => p[1]);
  const pad = 1.5;
  const minX = Math.min(...xs) - pad, minY = Math.min(...ys) - pad;
  const w = Math.max(...xs) - Math.min(...xs) + 2 * pad;
  const h = Math.max(...ys) - Math.min(...ys) + 2 * pad;
  const pts = (arr) => arr.map((p) => p.join(",")).join(" ");

  const svg = $("preview");
  svg.setAttribute("viewBox", `${minX} ${minY} ${w} ${h}`);
  svg.innerHTML =
    `<polygon class="cut" points="${pts(cut)}"/>` +
    `<polygon class="stitch" points="${pts(stitch)}"/>`;
}

function writeNotes(d, r) {
  const f = (n) => n.toFixed(2);
  $("notes").innerHTML = `
    <li>Cut <b>${d.panels}</b> panels, with the grain line parallel to the fabric's straight grain.</li>
    <li>Sew the side seams, right sides together, along the dashed line (no side seam allowance).</li>
    <li>Fold the top down <b>${f(r.top_allow)} in</b> once to make the casing for ${f(d.elastic)} in elastic. Stitch it, leaving a gap.</li>
    <li>Cut elastic about <b>${(d.waist - 1.25).toFixed(1)} in</b> (waist minus about 1.25 in, adjust to taste), thread it through, join the ends and close the gap.</li>
    <li>Turn the hem up twice, <b>${f(r.hem_allow / 2)} in</b> each time, and stitch.</li>`;
}

// ---------- download ----------
$("download").addEventListener("click", async () => {
  const data = readForm();
  if (hasEmptyField(data)) { showError("Please fill in all the measurements."); return; }

  const btn = $("download");
  btn.disabled = true;
  try {
    const res = await fetch("/api/pdf", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!res.ok) { showError(await errorFrom(res)); return; }
    const pages = res.headers.get("X-Pages");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "skirt_pattern.pdf";
    a.click();
    URL.revokeObjectURL(url);
    btn.textContent = `⬇️ Download again (${pages} pattern page(s) + 1 instruction page)`;
  } catch {
    showError("Could not reach the server. It may be waking up, please try again in a moment.");
  } finally {
    btn.disabled = false;
  }
});

// ---------- start-up ----------
async function init() {
  try {
    const res = await fetch("/api/papers");
    if (!res.ok) throw new Error("papers request failed");
    const papers = await res.json();
    $("paper").innerHTML = papers.map((p) => `<option>${p}</option>`).join("");
  } catch {
    showError("Could not load the paper sizes. The server may be waking up, please refresh in a moment.");
  }

  // redraw 250 ms after the last change, so we don't call the server on every keystroke
  $("form").addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(updatePreview, 250);
  });
  updatePreview();
}
init();