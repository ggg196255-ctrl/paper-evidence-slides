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
        alpha = image.getchannel("A").getextrema() if "A" in image.getbands() else (255,255)
        measured = {"alpha_range":alpha,"format": image.format, "pixels": list(image.size), "dpi": list(dpi), "mode": image.mode,
                    "compression": compression, "has_alpha": "A" in image.getbands()}
    width = first(req, "width_in", "width_inches"); height = first(req, "height_in", "height_inches"); target_dpi = first(req, "dpi", "resolution")
    checks = {"format": check("TIFF", measured["format"], measured["format"] == "TIFF")}
    checks["readable"] = check(True, True, True)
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
    data = path.read_bytes()
    measured = {"format":fmt.upper()}
    if fmt == "pdf":
        signature = data.startswith(b"%PDF-")
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            page = pdf.pages[0]
            measured["physical_size_in"] = [float(page.width)/72, float(page.height)/72]
            measured["font_names"] = sorted({c["fontname"].split("+")[-1] for c in page.chars})
            sizes = [float(c["size"]) for c in page.chars if c.get("upright")]
            if sizes and len(sizes)==len(page.chars):
                measured["min_font_size_pt"] = min(sizes)
            paths = page.lines + page.curves + page.rects
            strokes = [p.get("linewidth") for p in paths if p.get("stroke")]
            if strokes and None not in strokes:
                measured["min_line_width_pt"] = float(min(strokes))
            measured["vector_objects"] = len(paths)+len(page.chars)
            measured["images"] = len(page.images)
            measured["pages"] = len(pdf.pages)
    else:
        signature = data.startswith(b"%!PS-Adobe") and b"EPSF" in data.splitlines()[0]
        box = re.search(rb"^%%HiResBoundingBox:\s*(.+)$",data,re.M) or re.search(rb"^%%BoundingBox:\s*(.+)$",data,re.M)
        if box:
            x,y,u,v = map(float,box[1].split())
            measured["physical_size_in"] = [(u-x)/72,(v-y)/72]
        measured["font_names"] = sorted(set(re.findall(r"/(\S+) [\d.]+ selectfont",data.decode("latin1"))))
        measured["stroke_markers"] = data.count(b"stroke")
    return measured, {"format":check(fmt.upper(),fmt.upper() if signature else None,signature)}

def render(path, fmt, measured):
    from PIL import Image
    preview = path.parent/"preview.png"
    if fmt=="pdf":
        try:
            import pypdfium2 as pdfium
            with pdfium.PdfDocument(str(path)) as doc:
                doc[0].render(scale=2).to_pil().save(preview)
            measured["renderer"]="pypdfium2"
        except ImportError:
            subprocess.run(["pdftoppm","-singlefile","-png",str(path),str(preview.with_suffix(""))],check=True,timeout=60)
            measured["renderer"]="pdftoppm"
    else:
        gs = shutil.which("gs") or shutil.which("gswin64c") or shutil.which("gswin32c")
        if not gs:
            raise RuntimeError("Ghostscript unavailable")
        subprocess.run([gs,"-dSAFER","-dBATCH","-dNOPAUSE","-dEPSCrop","-sDEVICE=png16m","-r144",
                        "-sOutputFile="+str(preview),str(path)],check=True,timeout=60)
        measured["renderer"]=gs
    with Image.open(preview) as im:
        im.load()
        measured["preview_pixels"]=list(im.size)
    return preview

def verify(path, fmt, req):
    raster = fmt in ("tif","tiff")
    measured, checks, preview = {}, {}, None
    try:
        if raster:
            measured, checks = inspect_tiff(path,req)
            dpi = measured["dpi"]
            if all(dpi):
                measured["physical_size_in"]=[n/v for n,v in zip(measured["pixels"],dpi)]
        else:
            measured, checks = inspect_vector(path,fmt,req)
            preview = render(path,fmt,measured)
            checks["readable"]=check(True,measured["renderer"],measured.get("pages",1)==1)
    except Exception as exc:
        checks["readable"]=check(True,"not_verified",False)
        measured["inspection_error"]=str(exc)
    measured["bytes"]=path.stat().st_size
    for key, value in req.items():
        k = {"filename":"file_name","width_inches":"width_in","height_inches":"height_in",
             "resolution":"dpi","mode":"color_mode","tiff_compression":"compression",
             "transparency":"transparent","minimum_line_width":"min_line_width_pt",
             "file_size_max_bytes":"max_file_bytes","preserve_vectors":"vector_required",
             "font_family":"font","min_font_pt":"min_font_size_pt"}.get(key,key)
        actual, ok = "not_verified",False
        if k=="file_name":
            actual=path.name
            ok=actual==value and path.is_file()
        elif k=="format" and "format" in checks:
            actual=checks["format"]["measured"]
            ok=checks["format"]["pass"] and (str(value).lower()==fmt)
        elif k in ("width_in","height_in") and measured.get("physical_size_in"):
            actual=measured["physical_size_in"][int(k=="height_in")]
            ok=close(actual,value,0.02)
        elif k=="max_file_bytes":
            actual=measured["bytes"]
            ok=actual<=int(value)
        elif k=="transparent" and "alpha_range" in measured:
            actual=measured["alpha_range"]
            ok=(actual[0]<255 and actual[1]>0) if value is True else (value is False and actual[0]==255)
        elif k in ("min_line_width_pt","min_font_size_pt") and k in measured:
            actual=measured[k]
            ok=actual+1e-6>=float(value)
        elif k=="font" and measured.get("font_names"):
            actual=measured["font_names"]
            ok=all(n.lower().replace(" ","")==str(value).lower().replace(" ","") for n in actual)
        elif k=="vector_required" and "vector_objects" in measured:
            actual=[measured["vector_objects"],measured["images"]]
            ok=value is False or (actual[0]>0 and actual[1]==0)
        elif k=="compression" and raster and "compression" in measured:
            actual=measured[k]
            ok=str(value).lower().removeprefix("tiff_")==actual.lower().removeprefix("tiff_")
        elif k in ("dpi","color_mode") and k in checks:
            actual,ok=checks[k]["measured"],checks[k]["pass"]
        elif k=="dpi" and not raster:
            measured["rasterization_dpi_setting"]=value
            continue
        checks[key if key not in {"readable","physical_size_in"} else "request."+key]=check(value,actual,ok)
    return measured,checks,preview

def main():
    if len(sys.argv) != 4: raise SystemExit("usage: export_artwork.py REQUIREMENTS.json ARTWORK.py OUTPUT_DIR")
    req_path, script_path, out = map(Path, sys.argv[1:]); req = json.loads(req_path.read_text(encoding="utf-8-sig")); out.mkdir(parents=True, exist_ok=True)
    file_name = first(req, "file_name", "filename")
    if not file_name or Path(file_name).name != file_name or file_name in (".","..","preflight.json","result.json"): raise ValueError("Requirements need file_name.")
    output = out / file_name; fmt = str(first(req, "format", default=output.suffix.lstrip("."))).lower()
    if fmt not in ("tif", "tiff", "pdf", "eps"): raise ValueError(f"Unsupported target format {fmt!r}.")
    figure = load_figure(script_path); width = first(req, "width_in", "width_inches"); height = first(req, "height_in", "height_inches")
    figure.set_size_inches(float(width if width is not None else figure.get_figwidth()), float(height if height is not None else figure.get_figheight()), forward=True)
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
    measured, checks, preview = verify(output,fmt,req)
    measured["sha256"]=sha(output)
    tools={"renderer":measured.get("renderer","Pillow" if fmt.startswith("tif") else "not_verified")}
    report = {"file": str(output), "file_sha256": sha(output), "requirements_sha256": sha(req_path), "script_sha256": sha(script_path), "format": fmt, "measured": measured, "checks": checks, "all_pass": bool(checks) and all(item["pass"] for item in checks.values()), "preview": str(preview) if preview and preview.exists() else None, "tools": tools, "warnings": ["Visual clipping and glyph completeness require inspection of the rendered output."]}
    (out / "preflight.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__": main()


