"""Export a supplied make_figure() and measure the real TIFF/PDF/EPS file."""
import hashlib, importlib.util, json, re, shutil, subprocess, sys
from pathlib import Path

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def first(obj, *keys, default=None):
    for key in keys:
        if key in obj: return obj[key]
    return default
def check(required, measured, passed): return {"required": required, "measured": measured, "pass": bool(passed)}
def close(a, b, tol): return abs(float(a) - float(b)) <= tol

def load_figure(script_path):
    import matplotlib
    matplotlib.use("Agg", force=True)
    spec = importlib.util.spec_from_file_location("case_artwork", script_path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    if not callable(getattr(module, "make_figure", None)): raise ValueError("Artwork script must define callable make_figure().")
    figure = module.make_figure()
    if not hasattr(figure, "savefig"): raise TypeError("make_figure() did not return a matplotlib Figure.")
    return figure

def inspect_tiff(path, req):
    from PIL import Image
    with Image.open(path) as image:
        image.load(); dpi = tuple(float(v) if v is not None else None for v in image.info.get("dpi", (None, None))); compression = str(image.info.get("compression"))
        measured = {"format": image.format, "pixels": list(image.size), "dpi": list(dpi), "mode": image.mode,
                    "compression": compression, "has_alpha": "A" in image.getbands()}
    width = first(req, "width_in", "width_inches"); height = first(req, "height_in", "height_inches"); target_dpi = first(req, "dpi", "resolution")
    checks = {"format": check("TIFF", measured["format"], measured["format"] == "TIFF")}
    if target_dpi is not None:
        checks["dpi"] = check(target_dpi, measured["dpi"], all(v is not None and close(v, target_dpi, 1.1) for v in measured["dpi"]))
    if width is not None and height is not None and all(measured["dpi"]):
        physical = [measured["pixels"][0] / measured["dpi"][0], measured["pixels"][1] / measured["dpi"][1]]
        checks["physical_size_in"] = check([width, height], physical, close(physical[0], width, 0.02) and close(physical[1], height, 0.02))
    mode = first(req, "color_mode", "mode")
    if mode is not None: checks["color_mode"] = check(mode, measured["mode"], measured["mode"].upper() == str(mode).upper())
    compression = first(req, "compression", "tiff_compression")
    if compression is not None: checks["compression"] = check(compression, measured["compression"], str(compression).lower() in str(measured["compression"]).lower())
    return measured, checks

def inspect_vector(path, fmt, req):
    data = path.read_bytes(); text = data.decode("latin-1", errors="ignore"); measured = {"format": fmt.upper(), "bytes": len(data)}
    signature = data.startswith(b"%PDF-") if fmt == "pdf" else data.startswith(b"%!PS-Adobe")
    checks = {"format_signature": check(fmt.upper(), signature, signature)}
    width = first(req, "width_in", "width_inches"); height = first(req, "height_in", "height_inches"); box = None
    if fmt == "pdf":
        match = re.search(r"/MediaBox\s*\[\s*[-\d.]+\s+[-\d.]+\s+([\d.]+)\s+([\d.]+)\s*\]", text)
        if match: box = [float(match.group(1)) / 72, float(match.group(2)) / 72]
        measured["font_objects"] = len(re.findall(r"/Type\s*/Font\b", text))
    else:
        match = re.search(r"%%BoundingBox:\s*(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)", text)
        if match: box = [(int(match.group(3)) - int(match.group(1))) / 72, (int(match.group(4)) - int(match.group(2))) / 72]
        measured["font_markers"] = len(re.findall(r"(?:findfont|%%DocumentFonts)", text))
    measured["physical_size_in"] = box
    if width is not None and height is not None:
        checks["physical_size_in"] = check([width, height], box, bool(box) and close(box[0], width, 0.03) and close(box[1], height, 0.03))
    vector_required = first(req, "vector_required", "preserve_vectors")
    if vector_required is not None:
        raster_count = len(re.findall(r"/Subtype\s*/Image\b|colorimage|image\b", text))
        measured["embedded_raster_markers"] = raster_count
        checks["vector_preservation"] = check(bool(vector_required), {"embedded_raster_markers": raster_count}, not vector_required or raster_count == 0)
    return measured, checks

def main():
    if len(sys.argv) != 4: raise SystemExit("usage: export_artwork.py REQUIREMENTS.json ARTWORK.py OUTPUT_DIR")
    req_path, script_path, out = map(Path, sys.argv[1:]); req = json.loads(req_path.read_text(encoding="utf-8-sig")); out.mkdir(parents=True, exist_ok=True)
    file_name = first(req, "file_name", "filename")
    if not file_name: raise ValueError("Requirements need file_name.")
    output = out / file_name; fmt = str(first(req, "format", default=output.suffix.lstrip("."))).lower()
    if fmt not in ("tif", "tiff", "pdf", "eps"): raise ValueError(f"Unsupported target format {fmt!r}.")
    figure = load_figure(script_path); width = first(req, "width_in", "width_inches"); height = first(req, "height_in", "height_inches")
    if width is not None and height is not None: figure.set_size_inches(float(width), float(height), forward=True)
    minimum_line = first(req, "min_line_width_pt", "minimum_line_width")
    if minimum_line is not None:
        for artist in figure.findobj():
            getter, setter = getattr(artist, "get_linewidth", None), getattr(artist, "set_linewidth", None)
            if callable(getter) and callable(setter):
                try:
                    if getter() < float(minimum_line): setter(float(minimum_line))
                except (TypeError, ValueError): pass
    kwargs = {"format": fmt, "bbox_inches": None}
    dpi = first(req, "dpi", "resolution")
    if dpi is not None: kwargs["dpi"] = float(dpi)
    transparent = first(req, "transparent", "transparency")
    if transparent is not None: kwargs["transparent"] = bool(transparent)
    if fmt in ("tif", "tiff") and first(req, "compression", "tiff_compression"):
        kwargs["pil_kwargs"] = {"compression": first(req, "compression", "tiff_compression")}
    figure.savefig(output, **kwargs)
    if fmt in ("tif", "tiff") and first(req, "color_mode", "mode"):
        from PIL import Image
        with Image.open(output) as image:
            converted = image.convert(str(first(req, "color_mode", "mode"))); save_kwargs = {"dpi": image.info.get("dpi", (dpi, dpi))}
            if first(req, "compression", "tiff_compression"): save_kwargs["compression"] = first(req, "compression", "tiff_compression")
            converted.save(output, format="TIFF", **save_kwargs)
    measured, checks = inspect_tiff(output, req) if fmt in ("tif", "tiff") else inspect_vector(output, fmt, req)
    max_bytes = first(req, "max_file_bytes", "file_size_max_bytes")
    if max_bytes is not None: checks["file_size"] = check(max_bytes, output.stat().st_size, output.stat().st_size <= int(max_bytes))
    measured["sha256"] = sha(output); measured["bytes"] = output.stat().st_size
    tools = {}; preview = None
    if fmt == "pdf" and shutil.which("pdftoppm"):
        preview = out / "preview"; command = [shutil.which("pdftoppm"), "-f", "1", "-singlefile", "-png", str(output), str(preview)]
        completed = subprocess.run(command, capture_output=True, text=True); preview = preview.with_suffix(".png") if completed.returncode == 0 else None; tools["pdftoppm"] = completed.returncode
    report = {"file": str(output), "file_sha256": sha(output), "requirements_sha256": sha(req_path), "script_sha256": sha(script_path), "format": fmt, "measured": measured, "checks": checks, "all_pass": bool(checks) and all(item["pass"] for item in checks.values()), "preview": str(preview) if preview and preview.exists() else None, "tools": tools, "warnings": ["Visual clipping and glyph completeness require inspection of the rendered output."]}
    (out / "preflight.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__": main()

