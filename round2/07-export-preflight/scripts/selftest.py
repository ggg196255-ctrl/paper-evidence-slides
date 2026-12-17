"""Synthetic TIFF export test only; not an official scientific case."""
import json, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as temporary:
    work = Path(temporary); req = work / "requirements.json"; art = work / "art.py"; out = work / "out"
    req.write_text(json.dumps({"file_name": "figure.tiff", "format": "tiff", "width_in": 4, "height_in": 3, "dpi": 100, "color_mode": "RGB", "compression": "tiff_lzw", "max_file_bytes": 1000000}), encoding="utf-8")
    art.write_text("import matplotlib.pyplot as plt\ndef make_figure():\n    f,a=plt.subplots(); a.plot([0,1],[0,1]); a.set_xlabel('x'); a.set_ylabel('y'); return f\n", encoding="utf-8")
    subprocess.run([sys.executable, str(ROOT / "export_artwork.py"), str(req), str(art), str(out)], check=True)
    report = json.loads((out / "preflight.json").read_text(encoding="utf-8"))
    assert report["all_pass"] is True and report["measured"]["pixels"] == [400, 300]
print("PASS synthetic TIFF signature, dimensions, DPI, RGB, compression, and file-size checks")

