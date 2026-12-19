# Deck plan and change record

Minimum plan fields: `case_id`, `audience`, `duration_minutes`, `language`, `slide_count`, `constraints`, `sources`, `template`, optional `starting_deck`, `uncertainties`, and `slides`.

Each slide records: role, stable slide ID for edits, master/layout and placeholder IDs, one claim title, body items, evidence anchors, numeric tokens, figure/table/chart assets, speaker notes, and intended seconds. Each evidence anchor contains source ID, 1-based physical page, human locator, and verbatim quote.

For edits, `changes` is an array of `{slide_id, shape_id, operation, before, after, evidence, reason}`. Never use array position alone when a stable relationship/shape identifier is available. Preserve a hash inventory of untouched media and all out-of-scope slide XML.

Required runtime artifacts normally include `deck.pptx`, `deck.pdf`, `slide-*.png`, `deck_plan.json`, `evidence.json`, `changes.json`, `preflight.json`, and `result.json`; the actual case contract wins.

