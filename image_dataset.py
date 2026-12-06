"""
image_dataset.py — turn pictures into a ready-to-use dataset.

Two modes:
  1. Table / invoice / receipt / screenshot  -> OCR -> editable structured table
  2. Photo collection (product photos etc.)  -> image-feature dataset (size, brightness, colour ...)

OCR engine (first one found is used):
  - RapidOCR  : pip install rapidocr-onnxruntime     (recommended, no extra program needed)
  - Tesseract : pip install pytesseract + Tesseract application
"""
import colorsys
import hashlib
import io
import re
from collections import Counter

import numpy as np
import pandas as pd
import streamlit as st

try:
    from PIL import Image, ImageFilter, ImageOps
except Exception:  # pragma: no cover
    Image = ImageFilter = ImageOps = None

from bi_dashboard import PALETTE, _css, _style, _theme

_OCR = {"loaded": False, "name": None, "run": None}


# ================================================================ OCR engines
def get_ocr():
    """Return (engine_name, run(np_array)->[(text,x0,y0,x1,y1,conf)]) or (None, None)."""
    if _OCR["loaded"]:
        return _OCR["name"], _OCR["run"]
    _OCR["loaded"] = True

    try:
        from rapidocr_onnxruntime import RapidOCR
        eng = RapidOCR()

        def run(arr):
            res, _ = eng(arr)
            out = []
            for box, text, score in (res or []):
                xs, ys = [p[0] for p in box], [p[1] for p in box]
                out.append((str(text), min(xs), min(ys), max(xs), max(ys), float(score)))
            return out

        _OCR.update(name="RapidOCR", run=run)
        return _OCR["name"], run
    except Exception:
        pass

    try:
        from rapidocr import RapidOCR
        eng = RapidOCR()

        def run(arr):
            r = eng(arr)
            boxes, txts = getattr(r, "boxes", None), getattr(r, "txts", None)
            scores = getattr(r, "scores", None)
            out = []
            if boxes is None or txts is None:
                return out
            for i, box in enumerate(boxes):
                xs, ys = [p[0] for p in box], [p[1] for p in box]
                out.append((str(txts[i]), min(xs), min(ys), max(xs), max(ys), float(scores[i]) if scores is not None else 1.0))
            return out

        _OCR.update(name="RapidOCR", run=run)
        return _OCR["name"], run
    except Exception:
        pass

    try:
        import pytesseract
        from pytesseract import Output
        pytesseract.get_tesseract_version()

        def run(arr):
            d = pytesseract.image_to_data(Image.fromarray(arr), output_type=Output.DICT)
            out = []
            for i, txt in enumerate(d["text"]):
                if str(txt).strip() and float(d["conf"][i]) > 30:
                    x, y, w, h = d["left"][i], d["top"][i], d["width"][i], d["height"][i]
                    out.append((str(txt), x, y, x + w, y + h, float(d["conf"][i]) / 100))
            return out

        _OCR.update(name="Tesseract", run=run)
        return _OCR["name"], run
    except Exception:
        pass
    return None, None


def _prepare(data):
    """Bytes -> RGB numpy array, upscaled when small and contrast-stretched for better OCR."""
    im = Image.open(io.BytesIO(data))
    im = ImageOps.exif_transpose(im).convert("RGB")
    if im.width < 1200:
        f = 1200 / im.width
        im = im.resize((int(im.width * f), int(im.height * f)), Image.LANCZOS)
    im = ImageOps.autocontrast(im, cutoff=1)
    return np.asarray(im)


# ================================================================ words -> table (pure logic)
def words_to_cells(words, gap_factor=0.7):
    """Group OCR words into rows, then merge neighbouring words into cells. Returns rows of (text, x0, x1)."""
    if not words:
        return []
    med = float(np.median([w[4] - w[2] for w in words])) or 10.0
    ws = sorted(words, key=lambda w: (w[2] + w[4]) / 2)
    rows, cur, cy = [], [ws[0]], (ws[0][2] + ws[0][4]) / 2
    for w in ws[1:]:
        wy = (w[2] + w[4]) / 2
        if abs(wy - cy) > 0.6 * med:
            rows.append(cur)
            cur, cy = [w], wy
        else:
            cur.append(w)
            cy = (cy * (len(cur) - 1) + wy) / len(cur)
    rows.append(cur)

    out = []
    for r in rows:
        r = sorted(r, key=lambda w: w[1])
        cells, cell = [], [r[0]]
        for w in r[1:]:
            if w[1] - cell[-1][3] > gap_factor * med:
                cells.append(cell)
                cell = [w]
            else:
                cell.append(w)
        cells.append(cell)
        out.append([(" ".join(x[0] for x in c), min(x[1] for x in c), max(x[3] for x in c)) for c in cells])
    return out


def cells_to_matrix(cell_rows):
    """Align cells to columns using the most common cell count as the reference layout."""
    counts = Counter(len(r) for r in cell_rows if len(r) >= 2)
    if not counts:
        return [[r[0][0]] for r in cell_rows if r]
    n = max(counts, key=lambda k: (counts[k], k))
    ref = [r for r in cell_rows if len(r) == n]
    centers = [float(np.median([(r[k][1] + r[k][2]) / 2 for r in ref])) for k in range(n)]
    matrix = []
    for r in cell_rows:
        if len(r) == n:
            matrix.append([c[0] for c in r])
            continue
        row = [""] * n
        for text, x0, x1 in r:
            k = int(np.argmin([abs((x0 + x1) / 2 - c) for c in centers]))
            row[k] = (row[k] + " " + text).strip()
        matrix.append(row)
    return matrix


def to_number(s):
    """'৳1,250.50' / '$ 12' / '(45)' / '12%' -> float, else None."""
    if s is None:
        return None
    t = str(s).strip()
    if not t:
        return None
    neg = t.startswith("(") and t.endswith(")")
    t = re.sub(r"(?i)(bdt|tk|usd|eur|rs\.?|inr)", "", t)
    t = re.sub(r"[\s,$€£৳₹()%]", "", t)
    if not re.fullmatch(r"[-+]?\d*\.?\d+", t):
        return None
    v = float(t)
    return -v if neg else v


def matrix_to_df(matrix, header="auto"):
    if not matrix:
        return pd.DataFrame()
    ncol = max(len(r) for r in matrix)
    m = [list(r) + [""] * (ncol - len(r)) for r in matrix]
    use = header
    if header == "auto":
        first, body = m[0], m[1:]
        use = bool(body) and sum(to_number(x) is not None for x in first) <= len(first) / 3 \
            and any(to_number(x) is not None for r in body[:6] for x in r)
    if use:
        cols, seen = [], Counter()
        for i, h in enumerate(m[0]):
            h = str(h).strip() or f"Column_{i + 1}"
            seen[h] += 1
            cols.append(h if seen[h] == 1 else f"{h}_{seen[h]}")
        df = pd.DataFrame(m[1:], columns=cols)
    else:
        df = pd.DataFrame(m, columns=[f"Column_{i + 1}" for i in range(ncol)])
    for c in df.columns:
        txt = df[c].astype(str).str.strip()
        conv = txt.map(to_number)
        filled = txt.ne("").sum()
        if conv.notna().sum() > 0 and conv.notna().sum() >= 0.8 * filled:
            df[c] = conv
        else:
            df[c] = txt
    return df


def ocr_image_to_df(data, header="auto"):
    name, run = get_ocr()
    if run is None:
        raise RuntimeError("No OCR engine installed")
    words = run(_prepare(data))
    words = [w for w in words if str(w[0]).strip()]
    return matrix_to_df(cells_to_matrix(words_to_cells(words)), header), len(words)


# ================================================================ photo collection -> features
def _color_name(r, g, b):
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    if v < 0.18:
        return "Black"
    if s < 0.14:
        return "White" if v > 0.82 else "Gray"
    deg = h * 360
    for lim, nm in ((15, "Red"), (45, "Orange"), (70, "Yellow"), (160, "Green"), (200, "Cyan"), (255, "Blue"), (290, "Purple"), (335, "Pink")):
        if deg < lim:
            return nm
    return "Red"


def image_features(name, data):
    im = Image.open(io.BytesIO(data))
    fmt, (w, h) = (im.format or "?"), im.size
    has_alpha = im.mode in ("RGBA", "LA") or "transparency" in im.info
    rgb = ImageOps.exif_transpose(im).convert("RGB")
    small = rgb.resize((64, 64))
    arr = np.asarray(small, dtype=float)
    gray = np.asarray(small.convert("L"), dtype=float)
    edges = np.asarray(small.convert("L").filter(ImageFilter.FIND_EDGES), dtype=float)
    r, g, b = arr.reshape(-1, 3).mean(axis=0)
    rg, yb = arr[..., 0] - arr[..., 1], 0.5 * (arr[..., 0] + arr[..., 1]) - arr[..., 2]
    colorful = float(np.sqrt(rg.std() ** 2 + yb.std() ** 2) + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2))
    return {
        "image_name": name, "format": fmt, "width_px": w, "height_px": h,
        "megapixels": round(w * h / 1e6, 2), "aspect_ratio": round(w / h, 2),
        "orientation": "Landscape" if w > h else "Portrait" if h > w else "Square",
        "file_size_kb": round(len(data) / 1024, 1),
        "brightness": round(float(gray.mean()), 1), "contrast": round(float(gray.std()), 1),
        "sharpness": round(float(edges.std()), 1), "colorfulness": round(colorful, 1),
        "avg_red": round(float(r), 1), "avg_green": round(float(g), 1), "avg_blue": round(float(b), 1),
        "dominant_color": _color_name(r, g, b), "has_transparency": bool(has_alpha), "label": "",
    }


# ================================================================ UI
def _sig(files, extra=""):
    h = hashlib.md5(extra.encode())
    for f in files:
        h.update(f.name.encode())
        h.update(str(getattr(f, "size", 0)).encode())
    return h.hexdigest()


def _use_dataset(store_fn, df, key, source):
    c1, c2 = st.columns([3, 1])
    name = c1.text_input("Dataset name", value="image_dataset", key=f"{key}_name")
    c2.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
    ok = c2.button("✅ Use as dataset", type="primary", key=f"{key}_use", disabled=df is None or df.empty)
    if ok:
        clean = df.copy()
        clean = clean.dropna(how="all").reset_index(drop=True)
        store_fn(name.strip() or "image_dataset", clean, (name.strip() or "image_dataset") + ".csv", source)
        st.session_state["img_ds_done"] = f"Dataset '{name.strip() or 'image_dataset'}' is active with {len(clean):,} rows. Open Data Preprocessing or any AI page next."
        st.rerun()


def render_image_dataset_studio(store_fn, dark=False):
    t = _theme(dark)
    st.markdown(_css(t), unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("<div class='bi-sec' style='margin-top:0'>New · Pictures to dataset</div>", unsafe_allow_html=True)
        st.markdown("#### 📷 Create a ready-to-use dataset from pictures")
        st.caption("Upload a photo of a table, invoice or report, or a collection of product photos. "
                   "Review the result, fix any mistakes, and activate it as your dataset in one click.")

        if st.session_state.get("img_ds_done"):
            st.success(st.session_state.pop("img_ds_done"))

        if Image is None:
            st.error("Pillow is not installed. Run: pip install Pillow")
            return

        mode = st.radio("What is in your pictures?",
                        ["📄 Table, invoice or screenshot", "🖼️ Photo collection (products, shelves, items)"],
                        horizontal=True, key="img_ds_mode")
        table_mode = mode.startswith("📄")
        files = st.file_uploader("Upload picture(s)", type=["png", "jpg", "jpeg", "webp", "bmp", "tif", "tiff"],
                                 accept_multiple_files=True, key="img_ds_files")

        if table_mode:
            _table_mode(files, store_fn)
        else:
            _photo_mode(files, store_fn, t)


def _table_mode(files, store_fn):
    engine, _ = get_ocr()
    if engine:
        st.caption(f"Text reader: **{engine}** · tips: straight, well-lit, high-resolution pictures work best.")
    else:
        st.warning("No text-reading engine is installed yet. Run `pip install rapidocr-onnxruntime` and restart the app, "
                   "or type the table by hand below.")

    if not files:
        if not engine:
            st.markdown("**Manual entry**")
            seed = pd.DataFrame({"Item": [""], "Quantity": [None], "Price": [None]})
            edited = st.data_editor(seed, num_rows="dynamic", key="img_ds_manual", width="stretch")
            _use_dataset(store_fn, edited[edited.astype(str).ne("").any(axis=1)], "img_manual", "Manual table")
        return

    header = st.radio("First row of the table is", ["Detect automatically", "A header", "Data"], horizontal=True, key="img_ds_hdr")
    hdr = {"Detect automatically": "auto", "A header": True, "Data": False}[header]
    sig = _sig(files, str(hdr))
    res = st.session_state.get("img_ds_result")

    if engine and st.button(f"🔍 Read {len(files)} picture(s)", type="primary", key="img_ds_read"):
        frames, words_total, errors = [], 0, []
        bar = st.progress(0.0)
        for i, f in enumerate(files):
            try:
                df, nw = ocr_image_to_df(f.getvalue(), hdr)
                words_total += nw
                if not df.empty:
                    df.insert(0, "source_image", f.name)
                    frames.append(df)
            except Exception as exc:
                errors.append(f"{f.name}: {exc}")
            bar.progress((i + 1) / len(files))
        bar.empty()
        for e in errors:
            st.error(e)
        if frames:
            res = {"sig": sig, "df": pd.concat(frames, ignore_index=True), "words": words_total}
            st.session_state["img_ds_result"] = res
        else:
            st.warning("No readable table was found. Try a sharper, straighter or higher-resolution picture.")

    cols = st.columns(min(4, len(files)))
    for i, f in enumerate(files[:4]):
        cols[i].image(f.getvalue(), caption=f.name, width="stretch")

    if res and res.get("sig") == sig:
        st.markdown(f"**Detected table** · {len(res['df']):,} rows × {len(res['df'].columns)} columns · "
                    f"{res['words']:,} text pieces read. Edit any cell, add or delete rows, then activate.")
        edited = st.data_editor(res["df"], num_rows="dynamic", key="img_ds_editor", width="stretch")
        _use_dataset(store_fn, edited, "img_tbl", "Image OCR dataset")
    elif res:
        st.info("Pictures or options changed. Press the read button again.")


def _photo_mode(files, store_fn, t):
    if not files:
        st.info("Upload several photos to get a dataset with size, format, brightness, contrast, sharpness, "
                "colour and orientation for every picture. Use the empty **label** column to tag each photo "
                "(for example the product category).")
        return
    sig = _sig(files, "photos")
    cache = st.session_state.get("img_ds_photos")
    if not cache or cache["sig"] != sig:
        rows, errors = [], []
        bar = st.progress(0.0)
        for i, f in enumerate(files):
            try:
                rows.append(image_features(f.name, f.getvalue()))
            except Exception as exc:
                errors.append(f"{f.name}: {exc}")
            bar.progress((i + 1) / len(files))
        bar.empty()
        for e in errors:
            st.error(e)
        cache = {"sig": sig, "df": pd.DataFrame(rows)}
        st.session_state["img_ds_photos"] = cache
    df = cache["df"]
    if df.empty:
        return

    tiles = st.columns(min(8, len(files)))
    for i, f in enumerate(files[:8]):
        tiles[i].image(f.getvalue(), width="stretch")

    k = st.columns(4)
    k[0].metric("Pictures", f"{len(df):,}")
    k[1].metric("Avg. size", f"{df['megapixels'].mean():.1f} MP")
    k[2].metric("Avg. brightness", f"{df['brightness'].mean():.0f}/255")
    k[3].metric("Most common colour", df["dominant_color"].mode().iat[0])

    import plotly.graph_objects as go
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            fig = go.Figure(go.Scatter(x=df["brightness"], y=df["sharpness"], mode="markers", text=df["image_name"],
                                       marker=dict(size=11, color=PALETTE[0], opacity=.75)))
            fig.update_xaxes(title="Brightness")
            fig.update_yaxes(title="Sharpness")
            st.plotly_chart(_style(fig, t, "Brightness vs sharpness", 300), key="img_ds_sc", config={"displayModeBar": False})
    with c2:
        with st.container(border=True):
            g = df["dominant_color"].value_counts()
            fig = go.Figure(go.Pie(labels=g.index, values=g.values, hole=.6, textinfo="label+percent",
                                   marker=dict(colors=PALETTE, line=dict(color=t["card"], width=2))))
            fig.update_layout(showlegend=False)
            st.plotly_chart(_style(fig, t, "Dominant colours", 300), key="img_ds_pie", config={"displayModeBar": False})

    st.markdown("**Image dataset** · add a label for each picture if you want to classify or group them later.")
    edited = st.data_editor(df, key="img_ds_photo_editor", width="stretch", num_rows="dynamic")
    _use_dataset(store_fn, edited, "img_photo", "Image feature dataset")
