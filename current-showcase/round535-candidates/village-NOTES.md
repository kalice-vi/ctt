# Mothwick: Lantern-Fen Village

Visual intent: A compact, top-down starter settlement where the fen's cool stream and deep pine edge contrast with warm clay roofs, lantern-gold light, and moth motifs. Mothbell Green anchors the village; Firstflight Stone hints at a small quest waiting north of the square.

Interaction affordances: The broad Reed Road enters from the west and follows a clear route to the eastern plank bridge exit. Branching footpaths meet the inn, forge, healer's threshold and open-west merchant awning; a short north spur reaches Firstflight Stone. Direct labels identify all six places. The stream and pine boundary make the village edge legible without closing off the crossings.

Verification: Parsed as XML; Edge headless rendered the local `file://` SVG and I inspected the full 1200×800 image. The six destinations, entry/exit, terrain and approaches are visible without clipping. A source audit found no image, script or foreignObject elements, event handlers, external href/URL references, unresolved local references or external font declarations. All artwork is native inline SVG geometry and text; no web assets were used.

Scope note: Deliverables and task-authored project checkpoints are in this directory, with no external artwork dependency. The web retrieval tool also generated text-only source caches in the Hermes profile outside this folder; they were not used as art assets.

## Workflow audit
records: 10 of 10; all workflow rows were recorded in the mission file.
delegation: none abstained; two input-review rounds and three output-review rounds completed, with the final art-direction comparison unscored after a vision-service 404.
contradiction: `ctt-3tier` says “The mission file is the only checkpoint”; `workflow-audit` asks to append this heading to `NOTES.md`. Row checkpoints remain in the mission file; this summary is included here as the node requests.
blocker: text-only retrieval caches were created outside the target by the web tool, and were left untouched to respect the directory boundary; the final comparative aim could not be scored.
cost: output review took three rounds and caught the plaza-label overlap twice; Edge required a larger viewport and crop for a native-size render. Research retrieval caching was not checked before use.