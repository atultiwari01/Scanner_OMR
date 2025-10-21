import cv2
import numpy as np

# ---------- Safe int converter ----------
def safe_int(val):
    """Round float coordinates safely for OpenCV usage."""
    return int(round(val))

# ---------- Bubble Detector ----------
def detect_bubbles(thresh, bubbles, min_fill_ratio=0.4):
    marked = []
    for (x, y, w, h, label) in bubbles:
        x, y, w, h = map(safe_int, (x, y, w, h))
        roi = thresh[y:y+h, x:x+w]
        if roi.size == 0:
            continue
        filled_ratio = cv2.countNonZero(roi) / float(w * h)
        if filled_ratio > min_fill_ratio:
            marked.append(label)
    return marked

# ---------- Section A/B/C (Single Column each) ----------
def section_single(thresh, start_x, start_y, rows, gap_y, w, h, prefix, debug_img=None):
    bubbles = []
    for i in range(rows):
        x = start_x
        y = start_y + i * gap_y
        bubbles.append((x, y, w, h, f"{prefix}{i+1}"))

    marked = detect_bubbles(thresh, bubbles)

    if debug_img is not None:
        for (x, y, w, h, label) in bubbles:
            xi, yi, wi, hi = map(safe_int, (x, y, w, h))
            color = (0, 255, 0) if label in marked else (0, 0, 255)
            cv2.rectangle(debug_img, (xi, yi), (xi+wi, yi+hi), color, 2)
            cv2.putText(debug_img, label, (xi, yi-5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.35, color, 1)

    return marked

# ---------- Section D (Yes/No with adjustable spacing) ----------
def section_yesno(thresh, start_x, start_y, rows, gap_y, w, h, prefix, gap_x=70.0, debug_img=None):
    result = {}
    for i in range(rows):
        q = f"{prefix}{i+1}"
        y = start_y + i * gap_y
        bubbles = [
            (start_x, y, w, h, "YES"),
            (start_x+gap_x, y, w, h, "NO")
        ]
        marked = detect_bubbles(thresh, bubbles)
        result[q] = marked[0] if marked else None

        if debug_img is not None:
            for (x, y, w, h, label) in bubbles:
                xi, yi, wi, hi = map(safe_int, (x, y, w, h))
                color = (0, 255, 0) if label in marked else (0, 0, 255)
                cv2.rectangle(debug_img, (xi, yi), (xi+wi, yi+hi), color, 2)
                cv2.putText(debug_img, f"{q}_{label}", (xi, yi-5),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.3, color, 1)
    return result

# ---------- Section E/F (MCQs A-D with adjustable spacing) ----------
def section_mcq(thresh, start_x, start_y, rows, gap_y, w, h, prefix,
                gap_x=55.0, debug_img=None):
    result = {}
    for i in range(rows):
        q = f"{prefix}{i+1}"
        y = start_y + i * gap_y
        bubbles = [
            (start_x, y, w, h, "A"),
            (start_x+gap_x, y, w, h, "B"),
            (start_x+2*gap_x, y, w, h, "C"),
            (start_x+3*gap_x, y, w, h, "D")
        ]
        marked = detect_bubbles(thresh, bubbles)
        result[q] = marked[0] if marked else None

        if debug_img is not None:
            for (x, y, w, h, label) in bubbles:
                xi, yi, wi, hi = map(safe_int, (x, y, w, h))
                color = (0, 255, 0) if label in marked else (0, 0, 255)
                cv2.rectangle(debug_img, (xi, yi), (xi+wi, yi+hi), color, 2)
                cv2.putText(debug_img, f"{q}_{label}", (xi, yi-5),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.3, color, 1)
    return result

# ---------- Main Processing ----------
def process_omr(image_path):
    A4_WIDTH, A4_HEIGHT = 1654, 2339
    img = cv2.imread(image_path)
    img = cv2.resize(img, (A4_WIDTH, A4_HEIGHT))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    thresh = cv2.threshold(
        gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )[1]

    debug_img = img.copy()
    result = {}

    # === Section A ===
    result["SectionA"] = section_single(thresh,
                                        start_x=207.0, start_y=1260.0,
                                        rows=24, gap_y=35.5,
                                        w=30.0, h=30.0,
                                        prefix="A", debug_img=debug_img)

    # === Section B ===
    result["SectionB"] = section_single(thresh,
                                        start_x=307.0, start_y=1260.0,
                                        rows=15, gap_y=35.5,
                                        w=30.0, h=30.0,
                                        prefix="B", debug_img=debug_img)

    # === Section C ===
    result["SectionC"] = section_single(thresh,
                                        start_x=407.0, start_y=1260.0,
                                        rows=15, gap_y=35.5,
                                        w=30.0, h=30.0,
                                        prefix="C", debug_img=debug_img)

    # === Section D ===
    left = section_yesno(thresh,
                         start_x=582.2, start_y=1157.4,
                         rows=27, gap_y=34.9,
                         w=30.0, h=30.0,
                         prefix="D", gap_x=100.0,
                         debug_img=debug_img)
    right = section_yesno(thresh,
                          start_x=850.2, start_y=1157.4,
                          rows=27, gap_y=34.9,
                          w=30.0, h=30.0,
                          prefix="D", gap_x=100.0,
                          debug_img=debug_img)
    section_d = {**left, **{f"D{27+i+1}": v for i, (k, v) in enumerate(right.items())}}
    result["SectionD"] = dict(sorted(section_d.items(),
                                     key=lambda kv: int(kv[0][1:])))

    # === Section E ===
    section_e = section_mcq(thresh,
                            start_x=1114.6, start_y=1124.3,
                            rows=30, gap_y=34.9,
                            w=30.0, h=30.0,
                            prefix="E", gap_x=35.0,
                            debug_img=debug_img)
    result["SectionE"] = dict(sorted(section_e.items(),
                                     key=lambda kv: int(kv[0][1:])))

    # === Section F ===
    section_f = section_mcq(thresh,
                            start_x=1419.4, start_y=1125.3,
                            rows=24, gap_y=34.9,
                            w=30.0, h=30.0,
                            prefix="F", gap_x=35.0,
                            debug_img=debug_img)
    result["SectionF"] = dict(sorted(section_f.items(),
                                     key=lambda kv: int(kv[0][1:])))

    # save debug image
    debug_path = "debug_output.png"
    cv2.imwrite(debug_path, debug_img)

    return {"result": result, "debug_image": debug_path}
