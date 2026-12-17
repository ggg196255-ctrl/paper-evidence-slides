"""Synthetic positive and injected-defect tests for pipeline.py."""
import copy
import json
import tempfile
from pathlib import Path

from pptx import Presentation

import pipeline


ROOT = Path(__file__).resolve().parents[1] / "references"


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def must_fail(label, plan, root):
    try:
        pipeline.audit(plan, root)
    except ValueError as error:
        print(f"CAUGHT {label}: {error}")
        return
    raise AssertionError(f"Defect was not caught: {label}")


def main():
    original = json.loads((ROOT / "example.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="paper-evidence-slides-") as temp:
        work = Path(temp)
        (work / "example-source.txt").write_text(
            (ROOT / "example-source.txt").read_text(encoding="utf-8"), encoding="utf-8")

        template = Presentation()
        template.slides.add_slide(template.slide_layouts[1])
        template.save(work / "template.pptx")
        good = copy.deepcopy(original)
        good["template"] = "template.pptx"
        good["constraints"] = {"exact_slides": 2, "max_bullets_per_slide": 4,
                               "max_notes_body_overlap": 0.72}
        plan_path = work / "plan.json"
        dump(plan_path, good)
        out = work / "out"
        pipeline.build(plan_path, out)
        report = pipeline.verify(plan_path, out)
        assert report["slide_count"] == 2
        assert report["template_critical_parts_preserved"] is True

        case = {"case_id": "SYNTHETIC-NOT-OFFICIAL", "output_contract": {
            "editable_presentation": "path", "evidence_map": "path",
            "preview_files": [], "uncertainties": [], "run_status": "string"}}
        case_path = work / "case.json"
        dump(case_path, case)
        result = pipeline.result(case_path, plan_path, out)
        assert set(case["output_contract"]).issubset(result)
        assert result["case_id"] == "SYNTHETIC-NOT-OFFICIAL"
        assert result["status"] == "partial"

        fabricated = copy.deepcopy(good)
        fabricated["slides"][0]["body"][1] = "Reference mean 0.99 mm across three boards"
        must_fail("fabricated numeric token", fabricated, work)

        bad_page = copy.deepcopy(good)
        bad_page["slides"][0]["evidence"][0]["page"] = 2
        must_fail("invalid physical page", bad_page, work)

        copied_notes = copy.deepcopy(good)
        copied_notes["slides"][0]["notes"] = " ".join(copied_notes["slides"][0]["body"])
        must_fail("notes copy body", copied_notes, work)

        missing_evidence = copy.deepcopy(good)
        missing_evidence["slides"][1]["evidence"] = []
        must_fail("missing page evidence", missing_evidence, work)

        too_many = copy.deepcopy(good)
        too_many["slides"].append(copy.deepcopy(too_many["slides"][1]))
        must_fail("slide count breach", too_many, work)

    print("PASS synthetic build, template preservation, contract mapping, and five negative gates")


if __name__ == "__main__":
    main()

