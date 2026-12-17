"""Synthetic OOXML gate test only; not an official deck."""
import json, tempfile
from pathlib import Path
from pptx import Presentation
import deck_preflight

with tempfile.TemporaryDirectory() as temporary:
    root = Path(temporary); template = root / "template.pptx"; deck = root / "deck.pptx"
    presentation = Presentation(); slide = presentation.slides.add_slide(presentation.slide_layouts[1]); slide.notes_slide.notes_text_frame.text = "Synthetic note"; presentation.save(template)
    presentation = Presentation(template); presentation.save(deck)
    report = deck_preflight.audit(deck, template=template, min_font_pt=1)
    assert report["all_pass"] is True and report["slide_count"] == 1 and report["checks"]["template_critical_parts"]["pass"]
print("PASS synthetic PPTX package, notes, canvas, and template-critical OOXML checks")

