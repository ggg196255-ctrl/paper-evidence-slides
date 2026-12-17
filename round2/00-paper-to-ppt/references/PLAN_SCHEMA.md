# Plan interface

`pipeline.py` consumes UTF-8 JSON. Paths are relative to the plan file. The model authors scientific content; the program only verifies locators and constructs the deck.

```json
{
  "case_id": "case identifier",
  "template": "optional-template.pptx",
  "output_name": "deck.pptx",
  "sources": {"paper": "paper.txt", "supplement": "supplement.txt"},
  "constraints": {
    "min_slides": 1,
    "max_slides": 12,
    "exact_slides": null,
    "max_bullets_per_slide": 6,
    "max_notes_body_overlap": 0.72
  },
  "uncertainties": [],
  "slides": []
}
```

Each source text uses form-feed (`\f`) between physical pages. A slide has these fields:

| Field | Required | Meaning |
| --- | --- | --- |
| `role` | no | `question`, `method`, `result`, `limitation`, `takeaway`, or another honest role |
| `title` | yes | one page-level claim or necessary section title |
| `body` | yes | strings, or `{ "text": "...", "level": 0 }` objects |
| `notes` | yes | speaking cue that adds context, qualification, transition, or likely Q&A |
| `evidence` | yes | one or more verbatim anchors |
| `values` | for numbers | original printable numeric token and zero-based evidence index |
| `numeric_exemptions` | conditional | non-scientific token and reason; never a shortcut for an unsupported result |
| `uncertainty` | conditional | unresolved interpretation affecting this page |
| `master`, `layout`, `title_idx`, `body_idx` | conditional | exact template locations returned by `inspect` |
| `figure` | conditional | source image path, evidence index, name, and inch box |

Evidence and value examples:

```json
{
  "evidence": [{
    "source": "paper",
    "page": 7,
    "quote": "The treated group reached 0.42 mm (95% CI 0.38–0.46).",
    "locator": "Results, Fig. 3b, physical PDF p.7"
  }],
  "values": [{"token": "0.42 mm", "evidence": 0}],
  "numeric_exemptions": [{"token": "2026", "reason": "conference year supplied by the case"}],
  "figure": {
    "path": "fig3b.png",
    "evidence": 0,
    "name": "Paper Fig. 3b",
    "box": [7.2, 1.5, 5.4, 4.8]
  }
}
```

An anchor proves that text occurs at the locator; it does not prove the interpretation. Inspect the surrounding paragraph, caption, method, denominator, and uncertainty definition before authoring the claim.

