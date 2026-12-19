from pathlib import Path
import copy, json, sys
from PIL import Image
from pptx import Presentation
from pptx.util import Inches
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import pipeline
from case_tools import stage, render_record
if len(sys.argv) != 2: raise SystemExit("usage: acceptance_test.py NEW_TEST_DIRECTORY")
work=Path(sys.argv[1]).resolve()
if work.exists(): raise SystemExit("test directory must not already exist")
work.mkdir(exist_ok=True)
fixtures=work/"input";fixtures.mkdir(exist_ok=True)
case={"case_id":"synthetic-acceptance-not-official",
      "output_contract":{"type":"object","properties":{
          "editable_presentation":{"type":"string"},"presentation_pdf":{"type":["string","null"]},
          "slide_count":{"type":"integer"},"speaker_preview_files":{"type":"array","items":{"type":"string"}},
          "nested":{"type":"object","properties":{"evidence_map":{"type":"string"}}},
          "status":{"type":"string","enum":["ok","partial"]}}}}
(fixtures/"case.json").write_text(json.dumps(case),encoding="utf-8")
p=Presentation()
marker="Editable source-deck marker"
for i in range(2):
    slide=p.slides.add_slide(p.slide_layouts[1]);slide.shapes.title.text=f"Draft {i+1}"
    shape=slide.shapes.add_textbox(Inches(0.5),Inches(7),Inches(4),Inches(.25))
    shape.text=marker
p.save(fixtures/"start.pptx")
staged=stage(fixtures,work)
assert staged["inventory"][0]["slides"]==2
src=work/"example-source.txt"
src.write_bytes((root/src.name).read_bytes())
plan=pipeline.load_json(root/"example.json")
plan.update({"template":"input/start.pptx","deck_mode":"edit","constraints":{"exact_slides":2,"min_font_pt":11}})
plan["slides"][0]["title_font_pt"]=22
f=work/"plan.json";pipeline.write_json(f,plan)
out=work/"out"
deck=pipeline.build(f,out)
assert all(any(getattr(x,"text","")==marker for x in s.shapes) for s in Presentation(deck).slides)
bad=copy.deepcopy(plan);bad["slides"][0]["values"][0]["token"]="0.4"
try: pipeline.audit(bad,work)
except ValueError: pass
else: raise AssertionError("accepted numeric prefix")
bad=copy.deepcopy(plan);bad["slides"][0]["body_font_pt"]=8
badfile=work/"bad-plan.json";pipeline.write_json(badfile,bad)
try: pipeline.build(badfile,work/"invalid")
except ValueError as e: assert "font" in str(e)
else: raise AssertionError("below minimum")
partial=pipeline.result(fixtures/"case.json",f,out)
assert partial["presentation_pdf"] is None and partial["slide_count"]==2
assert partial["nested"]["evidence_map"].endswith("evidence.json") and partial["status"]=="partial"
print("PASS: case discovery, real template preservation during in-place edits, font minimum, numeric prefix rejection, nested typed contract, honest unrendered status.")
