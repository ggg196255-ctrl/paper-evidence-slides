# Prior art and design boundary

This implementation is original and uses no copied source code. The following public projects informed the problem decomposition:

- [sprw-li/paper-to-academic-deck](https://github.com/sprw-li/paper-to-academic-deck) demonstrates contract-driven output, measurable evidence gates, template preservation, note/body separation, and honest renderer fallback for the same Bohrium topic.
- [MoSwwzc/evidence-slides](https://github.com/MoSwwzc/evidence-slides) separates scientific sources from visual references and plans each slide around a claim, evidence, conclusion, and transition.
- [Chen-Po/research-slides-skill](https://github.com/Chen-Po/research-slides-skill) shows useful density audits, editable equations, source-bearing notes, reproducible builds, and safe revision of hand-edited decks.
- [HKUDS/Paper2Slides](https://github.com/HKUDS/Paper2Slides) is a broader paper-to-slide pipeline reference.
- [PptxGenJS](https://github.com/gitbrent/PptxGenJS) and [SciencePlots](https://github.com/garrettj403/SciencePlots) informed editable presentation and scientific chart expectations; this submission does not vendor either project.

The contribution here is deliberately narrow: a compact plan interface plus deterministic gates for verbatim evidence, numeric tokens, note separation, template-critical OOXML parts, build reopening, preview presence, and unknown output-contract shaping. It does not claim a new paper-understanding model or a new rendering engine.



## v3 design comparison

- [paper-to-academic-deck](https://github.com/sprw-li/paper-to-academic-deck), same-challenge public example. Its documented intake, independent checks, and explicit nonfaithful-render status informed our independent implementation. No source code, examples, assets or prepared answers from that entry are included. Its competition score is not asserted.
- The leaderboard records are used only to set the score target; hidden examples, private submissions, and grader internals are not used.
