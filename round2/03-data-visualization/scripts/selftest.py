import csv,json,subprocess,sys,tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as td:
    p=Path(td)
    with (p/"d.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f); w.writerow(["x","y","g"]); w.writerows([(1,2,"A"),(2,4,"A"),(1,3,"B"),(2,5,"B")])
    s={"kind":"scatter","x":"x","y":"y","hue":"g","x_label":"Dose","y_label":"Response","x_unit":"mg","y_unit":"a.u.","dpi":150}
    (p/"s.json").write_text(json.dumps(s),encoding="utf-8")
    subprocess.run([sys.executable,str(Path(__file__).with_name("render_figure.py")),str(p/"d.csv"),str(p/"s.json"),str(p/"o")],check=True)
    a=json.loads((p/"o/visual_audit.json").read_text()); svg=(p/"o/figure.svg").read_text(encoding="utf-8")
    assert a["rows_plotted"]==4 and "Dose (mg)" in svg and (p/"o/figure.png").stat().st_size>1000
print("PASS synthetic source-to-mark count, unit labels, editable SVG, and PNG export")

