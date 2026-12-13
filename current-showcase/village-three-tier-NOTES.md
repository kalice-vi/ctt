# Mothbell Hollow

Visual intent: A moss-and-copper starter settlement around Rootbell Green, where lantern moths gather over the Mothglass Run. Plan-view roof footprints and cut thresholds keep buildings on the same ground plane as paths and plaza. Warm lanterns contrast with sage woodland and cool water.

Interaction affordances: The western Old Root Road is marked IN; Low Mere Way is marked OUT and crosses the stream on a timber bridge. A continuous walkable route network reaches the commons, inn, forge, herbalist, market counter and First Oath Cairn. Six numbered markers match the compact header key; service doors and the market approach meet the paths.

Verified: XML parse PASS; offline Chromium render 1200×800; measured text bounds inside viewport; 171 inline vector shapes, zero image/script/style/foreignObject, no external href/paint references or unresolved internal uses, generic serif/sans-serif families. The final route-to-market, bridge alignment, legend spacing and exit sign were re-rendered. No independent visual sign-off was available because vision analysis was rate-limited.



## Workflow audit
records: 10 of 10
skipped: none
friction: `vision_analyze` returned HTTP 429 on final screenshot reviews; reviewers could only grade the SVG source. The earlier visual-only pass saw a prior render and found route/marker issues.
delegation: final full-set output reviewers returned source-based grades, not an independent image inspection | documented in review-output
contradiction: creative-asset workflow rows 9–10 require level-up then workflow-audit, but level-up guide says “This is the last row. Nothing follows it.” | followed the workflow table and recorded both
blocker: no final independent visual sign-off despite repeated attached-image attempts; used offline Chromium, pixel-map crops and geometry checks, and disclosed this limit
cost: seven output-review rounds plus two input-review rounds; reviews found actionable defects, but repeated source reads and failed image calls consumed time without independent final visual validation

