# Template adaptation checks

Record per slide: master relationship, layout relationship/name, title/body placeholder IDs, title/footer boxes, page number field, theme fonts, theme colors, direct overrides, figure fit/crop, minimum font, overflow review, and render result.

Global checks: slide dimensions match template; critical theme/master/layout XML hashes remain; every page uses an inherited layout; recurring footer/branding remains master-owned; required roles have a documented layout mapping; all source figures keep aspect ratio and readable axes/legends; PDF and PNG page counts match; font substitution is measured rather than guessed.

Any exception belongs in `adaptation_report.json` with the exact slide, expected rule, measured value, severity, evidence, and remediation.

