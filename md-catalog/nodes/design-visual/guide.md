# Design: what a visual deliverable needs

Read this when the deliverable is meant to be looked at — an illustration, map, poster,
scene or UI — and before you plan the build.

## Art direction first

State the art direction (palette, depth, lighting, texture, density) and the concrete
visible criteria you will judge by.

A flat diagram that only enumerates the required items is not equivalent to the illustrated
playfield, map, poster or asset the brief asks for.

## Density and integration

Plan a density and integration pass for scenes:

- secondary props per zone — fences, carts, barrels, plants, signage, figures — varied
  rather than cloned repeats
- worn ground or aprons where structures meet terrain
- lighting that separates foreground from background

Density is not item count. Twenty identical crates do not make a harbour busier than five
varied ones in the right places.


## Commit the look before you build it

A visual decision made only in your head cannot be reviewed, and by build time it is invisible. Put it in
the plan now, while it costs one call to change:

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="design-visual",
             payload={"plan": {"visual": {
                 "subject": "<what the viewer must recognise, and the parts that make it recognisable>",
                 "composition": "<where it sits in the frame, and what the eye lands on first>",
                 "palette": "<the colours and what they carry>",
                 "size": "<the display size this is drawn for>"}}})

The `subject` line is the one to get right: name the parts that make it identifiable - not the category
it belongs to. "A bird" fails review; "a pelican, with the long bill and the throat pouch that hangs
below it" can be checked against the picture.

## Where this page sits

This is one page of a longer workflow. Its guidance is only the part that belongs to this
step, and the work of this step is what the text above asks for — nothing more.

When you have done what this page asks, advance - and record it in the same mission:

    ctt_task(action="checkpoint", mission_id="<mission id>", event_key="design-visual",
             payload={"plan": {"visual": ...}})
    ctt_workflow(action="next", page_id="design-visual", source_tool_call_ids=["<the checkpoint call id>"])

An advance with an empty `source_tool_call_ids` is a page you read and did not act on. Reading is
necessary and it is not the work.

## Where this page ends

The page after this one is **`design-projection`**. Advance only when what this page asked for is recorded, and
name that page in the `next` call — do not guess it from the table, and do not stop here on the
grounds that the artifact already exists. A page that was read but not acted on is not progress.
