# Intent-frame review checkpoint — not approved for installation

The initial standalone CLI import error was fixed, and targeted intent/safety tests now pass. The full suite and independent review **have not passed for this revision**. This is a work-in-progress development branch, not a release or a benchmark treatment.

The independent review of the immediately preceding source revision found cross-domain misroutes even after earlier counterexamples were covered. The reproducible classes are:

- A marketing email campaign or incident runbook expressed without the exact keyword pair remains unrecognized; a lesson/storyboard about marketing is mistaken for marketing.
- A vocabulary quiz, poem, or Python script may become `general` despite an explicit action/target.
- Example or quotation scope can consume the next independent command, or lose scope over a newline.
- Coordinated prohibitions may be mistaken for positive edits; genuine contrasting requests may be dropped.
- Output destination formats such as `CSV → JSON`, quoted `CSV`, and Excel workbook are confused with input format.
- Direct helper inputs are not always preprocessed exactly as workflow packets.

**Next safety gate:** Replace brittle keyword/regex scope assumptions with an unambiguous local action-target/output representation, add packet-level cross-domain counterexamples, require a full final-hash suite and independent review. Until then, keep plugin installation and the CTT-only creative reruns blocked. The published comparator clips and four comparator SVGs stay frozen. This checkpoint does not consume one of the five permitted CTT creative cycles.
