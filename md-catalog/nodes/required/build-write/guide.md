# Build: write the artifact

> **Precondition, before the first byte of the artifact.** Open the mission file. If it has no
> `## Criteria` section with `id: <slug> | tier: <N>` lines, you have not planned — go to `design-plan`.
> A run that writes the artifact first cannot be graded, and measured twice: two rounds drew a file with
> no criteria at all.

> **Before you leave this node, append one block to the mission file at**
> `<the mission file you opened in row 1, beside the artifact>` — **the same file every node writes to, never a second one, and never
> a relative `mission/` path.** Anchor the `patch` on the previous record's ticked line — `- [x] <n> <name>`, which
> appears once — never the file's last line. Full rule: `nodes/required/checkpoint/guide.md`.

Read this when you are about to write. Read `build-verify` before you claim it works.

## Skeleton on your own judgment first, then review it against the plan

The criteria are a checklist for *grading*, not a recipe for *making*. A run that opens the criteria
list and works through it one id at a time builds one piece per criterion — a label for this, a panel
for that, an extra section for the third — and the result satisfies every id while reading as a
collection of parts rather than as one artifact. Every requirement is met and the thing is worse than
what a single pass would have produced.

So the build happens twice: first the shape, then the requirements.

**First pass — a skeleton on judgment alone, with the criteria put away.** Re-read the request and the
plan, then lay out the whole thing the way an outline works for a long piece of writing: the parts in
their places, the proportions between them, the order a reader moves through, where each named thing
sits. Structure, not finish. Do not try to make it good yet; try to make it **whole and correctly
shaped**. A skeleton that is complete and rightly proportioned is what every later step can work on; a
beautifully finished fragment is what no later step can fix.

This pass has no criteria because **it is not being graded**. The grading happens in the second pass.
That is not a loophole, it is the division of labour: the first pass decides the shape, the second
decides whether the shape carries the requirements. A skeleton that cannot carry them has failed, and
the second pass is where that gets discovered.

**Second pass — review your own skeleton against the plan and the criteria.** Open them and walk the
artifact id by id. For each one, find the thing that carries it, and sort the result into three
outcomes:

1. **Already carried.** Record what you observed and move on. On a good first pass this is most of the
   list, and it costs nothing.
2. **Missing, and the shape can take it.** Add it at the place it belongs, in the form the artifact
   already uses. An addition bolted on from outside is a defect even though the id now passes.
3. **Missing, and the shape cannot take it.** The composition has no place for it, or satisfying it
   would mean attaching a second design to the first. **The first pass chose wrong: rebuild the whole
   shape and re-check every id from the first one.** Not "put the missing piece somewhere" — a shape
   that cannot hold the requirements is the defect, and patching around it yields something both
   awkward and incomplete.

Then **re-order the remaining work so every unmet id is reached before the budget runs out.** What is
still open is not a pile of to-dos, it is a plan you sort: the blocking ones before the things that
depend on them, the cheap independent ones first, and anything needing a rebuild started early because
it is the expensive one. A run that ends with ids it never reached has mis-ordered its own work; it did
not run out of time unexpectedly.

Those last two paragraphs are why this section exists. A run that can only add produces the artifact
described at the top of this file: complete, compliant, and worse. A run that can call its own shape
wrong, rebuild it, and re-plan the order is the only one that recovers from a bad first pass.

**Neither pass excuses the other.** "I built it on judgment, it looks right" is a claim with no
evidence behind it. And the criteria are not optional because a first pass felt good — they exist
because judgment alone missed things measurably: the element three rounds running failed to appear, the
requirement a review quietly rewrote out of the list. The first pass is fast and shaped; the second is
where the requirements are actually met.

### Record which pass produced the artifact you shipped

```
build: pass 1 skeleton; pass 2 carried 7, added 2, rebuilt 1 (shape could not hold two ids), re-ordered 3
```

or

```
build: pass 1 skeleton; pass 2 confirmed all 10 from the first shape, no additions
```

The second line is a legitimate and good outcome. A run that reports it laid the work out correctly
once and then checked honestly, which is the whole point.

## Write the file with the file tool, not with a shell

Use `write_file` for the artifact. A shell heredoc — `cat > artifact.ext <<'EOF'` — is the wrong
tool and fails in a way that looks like a content problem instead of a shell problem. Long text
carries quotes, and a heredoc nested inside a quoted shell argument terminates the wrong `'`,
producing `unexpected EOF while looking for matching '` with `exit_code: 2`.

That failure is worth recognising because it is easy to misread: the command returns, no file
exists, and the next turn writes the same thing again. In a measured round an arm lost its entire
artifact to exactly this — two identical heredoc attempts, both `exit_code: 2`, no file, and a
final answer that described a scene it never wrote.

If you must use a shell for a genuinely shell-shaped job, quote nothing that contains markup. For
writing a file, `write_file` needs no quoting and confirms `bytes_written` and `verified`.

## Own exactly what you change

Edit only owned files. Keep the change reviewable. Do not modify runtime authority,
credentials or shipped catalog material during an ordinary task.

## Serve the whole request, not one label

The main model executes all requested outcomes, not merely the artifact implied by one
routing label. Independent outputs stay in its inventory until checked, and large lists can
be completed in batches.

A routing label is a hint about the shape of the work, never a reason to drop a deliverable
the user asked for.

## The furniture must not outrank the subject

Every artifact carries two kinds of thing: the **subject**, which is what the request asked to be made,
and the **furniture**, which is everything that helps a reader orient — a title, a heading, a legend, a
key, a caption, a scale, a border, a footer. Furniture is not optional and it is not the problem. The
problem is proportion: when the furniture occupies more of the frame's attention than the subject does,
the reader sees a labelled diagram of the subject rather than the subject.

Measured: a delivered map earned four independent complaints out of ten that it *"reads as a branded
infographic rather than an explorable playfield"* — every named place was present and correctly drawn,
and the artifact still missed the request, because a title block and a wayfinder key took the top of the
canvas. Nothing was missing. The balance was wrong, and a balance defect is invisible to every
completeness check because every part is there.

The test is a comparison, not a count, and you can run it before anyone else sees the artifact:

1. **Cover the furniture and look.** If the subject still reads as the thing that was asked for, the
   furniture is doing its job. If covering it reveals that the subject was mostly decoration around a
   layout, the furniture was carrying the artifact.
2. **Give the subject the majority of the frame.** Whatever the artifact is, the thing requested should
   occupy most of it. A key, a legend or a header that takes more than roughly a fifth of the frame is
   competing, not annotating.
3. **Label at the point of use before adding a key.** A key exists for what cannot be labelled in place.
   If every entry in it could sit next to the thing it names, the key is a second copy of the subject
   drawn in the most expensive space on the canvas.

The same rule in other clothes: a report whose headings and boilerplate outweigh its findings, a chart
whose legend and gridlines outweigh the data, a slide whose chrome outweighs the content, a document
whose front matter runs longer than its body. The ask is always the subject; everything else is in
service of it.

**Deleting furniture moves its information; it does not delete it.** The third test above says a key
holding only things that could be labelled in place is a second copy of the subject. It does not say the
key may be removed and its contents dropped. Measured: a map that carried 28 label elements including a
numbered wayfinder key was revised under this rule and came back with 10, because the legend entries
were the destinations' names and they left with the legend. Reviewers marked that revision down for
exactly the loss while praising the same destinations in the unrevised comparator, which held seventeen
labels and no key at all. The correct revision spends the key's text on the drawing: put each name
beside the thing it names and let the drawing carry the index, so the count of *labelled things* stays
the same or rises while the count of *label boxes* falls.

**A subject short of incident reads as a placeholder, and that is a different failure from proportion.**
The same measurement shows it: the artifact that lost its head-to-head did so at 153 drawn elements and
18.3 KB against 202 and 26.6 KB in the one that won, and the reviewers' words were "less richly
differentiated" against "layered buildings, trees, textures, shadows". No test above catches this,
because every part was present and in proportion - there was simply less of it.

The test is comparative, and you can run it before anyone looks. Name a real artifact of the same kind,
count its distinct drawn elements, and count yours: a subject carrying a quarter fewer is not a spare
version of that artifact, it is a schematic of it. Then look at every region you drew. Each one holds
either deliberate incident - structure, texture, variation, something happening - or deliberate
emptiness a viewer reads as intended, such as open water or sky. A large flat field that is neither is
an unfinished region, and a reader will call it flat long before they call it minimal.

The two failures pull against each other, which is why both are written down. Cut the furniture to give
the subject the frame; do not cut the subject to give it air.

## Read the skill before you write the thing it makes

Planning tells you what to produce. It does not tell you how, and a plan cannot: a model that has
never laid out a mechanical assembly cannot invent its geometry from a criterion, and one that has
never mixed a palette cannot derive a colour scheme from "warm and coastal". This gap is real, it is
measurable, and it is the single biggest reason a well-planned artifact comes out looking amateur.

**The measured shape of it.** A run planned twenty-two criteria, researched eight sources, wrote the
plan and the review — and then built. Its craft score was 4 out of 10. Every process row was ticked;
nothing in the run had ever taught it what the thing should look like. Two rounds of that, and the
second one's self-review named the defect in its own words: *"the slanted elements are shaded and
coloured like the structure... they read primarily as structural members rather than biological
limbs."* It could see the failure. It had no technique to fix it with, because no row of the
workflow was ever about technique.

**So before you write the artifact, look for a procedure.** Not a description of the result — a
procedure. In priority order:

1. **A node in this catalogue.** `md-catalog/nodes/optional/` holds the ones the folded workflows do
   not carry, and a workflow of your own making carries whichever you select. If one fits, open it and
   follow it. That is what the catalogue is for, and using it costs one file read.
2. **A skill installed in the runtime.** Your host may carry skills that encode exactly the technique
   you need — how to lay out a type scale, how to build a sloped roof that reads as a roof, how to
   prime a surface before coating it, how to structure a React component. Look before you conclude
   there are none; a run that never listed what it had available cannot claim it had nothing.
3. **A public source for the technique** — a specification, a reference implementation, an
   authoritative guide, a library with documentation. The `research` and `research-calibration` nodes
   cover how to judge one; the point here is that *"what does a good one of these look like,
   mechanically"* is a researchable question and the answer is usually already written down.
4. **Nothing.** Then you write it from what you know, and you say so in the record:
   `technique: none found — wrote from general knowledge`. That line is the signal that this task is a
   candidate for a new node.

**The order is a preference, not a gate.** A fitting node beats a public source because a node has
already been shaped for this workflow. A public source beats nothing. What is not allowed is skipping
straight to step 4 without having looked.

## Write the technique down as a node, or say why you did not

If step 4 happened — nothing fit — you learned something the next run should not have to learn again.
That is a node, and writing it is part of finishing this task rather than a separate favour to the
future.

**The bar for a reusable node.** A node is a procedure another run can follow without you: numbered
steps, named tools, and a check after each step that tells the follower whether it landed. If you
cannot state the check, you have a description of the result, not a technique, and it belongs in the
mission file as a note rather than in the catalogue.

```
md-catalog/nodes/optional/<what-it-does>/guide.md
```

Rules for the file, and they are the rules this catalogue already holds itself to:

- **Domain-neutral in its language, specific in its numbers.** The steps talk about *the part*, *the
  joint*, *the primary surface* — never about the artifact you happened to be drawing. The numbers
  stay concrete: an angle, a ratio, a count, a threshold.
- **It names a check per step**, phrased so a follower can fail it: *"the two ends meet within one
  unit of the stated tolerance"* rather than *"ensure a good join"*.
- **It does not restate a node that already exists.** If your procedure is two steps of `design-visual`
  plus a new third, the new third is the node and the other two are a pointer.
- **Length follows the procedure.** A four-step node is four steps. Padding it to look thorough makes
  it worse, and the catalogue's own standard is density, not length.

Then record it, because a node nobody can find is the same as a node nobody wrote:

```
technique: wrote nodes/optional/<name> — <what it teaches in six words>
```

**If a node already covered it and you used it**, say that instead, with the path. Two runs that both
needed the same technique should not both be inventing it, and the record is how that gets noticed.

## Check the plan before deepening

Check the core, frame and relationship contracts from the plan before going deeper into a
branch. A changed assumption, or a failed cross-part integration, needs a checkpoint and a
replan — not a cosmetic local patch.

## A Decision is advice

A Decision result is a recommendation, not an instruction to abandon a better-supported
approach. If you disagree, record the reason and continue safely within user/host authority
and side-effect limits.

Guidance does not make a rejected runtime gate usable. Report that separately instead of
claiming CTT selected a workflow.

## Build order

The artifact exists before this page is cleared. Clearing `build-write` is a claim that
something was written to disk, so write first and checkpoint the write second: a run that
walks every page without a file on disk has produced a record of reading, not a deliverable.
In a measured round one arm cleared this page nine seconds after opening it, called `pwd` six
times over the whole run, and never invoked a write tool - the walk looked complete while the
directory held only the brief.

Checkpoint the loop once, at the end of the build, not after each step. Every checkpoint is a
turn the main model does not get back; eighteen of them in a twenty-nine-call run leaves too
few turns to draw anything at depth, and depth is what the artifact is judged on.

Aim for a first usable artifact or end-to-end slice, check its core behaviour, then polish or
expand within the recorded budget. Prefer a vetted reusable component to duplicate work, and
record its source and licence.

## When a tool fails

Diagnose, then try one bounded different route. Do not repeat an unchanged call and call the
failure a limitation.

## If the artifact is looked at, look at it before you hand it over

This applies to anything a person sees rather than queries: a page, a chart, a diagram, a scene, a
map, a slide, a poster, a rendered video frame. Source that is internally consistent can still be
wrong on screen, and the screen is what was asked for.

1. **Render it at the size it will be used.** Open the artifact in the browser tool and capture it,
   full frame, at the width the brief implies. Do not judge a 1200px scene from a 300px thumbnail
   and do not judge it from the source at all.

   **If you have no browser tool, Chrome headless is the renderer and it is on disk.** This is not a
   rare case — a CLI run has no browser tool, and a run that stops there reports "no renderer
   available" and grades the source it never saw. Measured over eighteen runs: every one of them
   named a missing part in the artifact as a defect of the plan, while none of them had rendered the
   file once.

   ```bash
   "<verified absolute path to browser executable>" \
     --headless=new --disable-gpu --hide-scrollbars \
     --window-size=<full-artwork-width>,<full-artwork-height> \
     --screenshot="<absolute native output path>" "file:///<absolute path to artifact>"
   ```

   `msedge.exe` under `/c/Program Files (x86)/Microsoft/Edge/Application/` takes the same flags. Check
   the PNG exists and is larger than a few KB before calling it; Chrome writes "N bytes written to
   file" on success and writes nothing on failure. Then call the vision tool on that PNG.

   A rasteriser is not required and its absence is not a reason to skip the look. Absence of a
   browser *tool* is not absence of a browser.
2. **Look at the image.** Call the vision tool on the capture and ask it what is actually in the
   picture: how many of each thing the brief named, whether they are where they should be, whether
   anything overlaps, collides, is clipped at an edge, or carries text that is broken. A missing
   element and a misplaced element look identical in source and obvious in the picture.
3. **Only then claim it works.** The render is the check. "It should be there" is not a check.

Three failure modes this catches that reading the source never will: an object that exists in the
document but renders outside the viewport; a label that overlaps the thing it names; and text that
is subtly corrupted, which reads fine as a string and wrong as pixels.

If the deliverable moves — an animation, a transition — capture at least the first, middle and last
frame. One frame proves a still, not an animation.

### Verify each artifact-repair batch

Name the defect, make a coherent batch of changes to the artifact, then render the changed bytes
and inspect the affected regions. Record the observed before/after result; if the defect persists,
repair again rather than treating the diff as proof. Mission-file and companion-note edits do not
count as artifact repairs. One inspection can verify several changes in a batch.

The requirement is freshness and coverage, not a numerical ratio of tool calls. Do not manufacture
extra screenshots to balance a counter. A changed artifact with no subsequent look remains unverified.

### Draw something whole before you draw it well

A first complete pass at any quality beats a perfect fragment, because every later step — render, look,
repair, review — needs a whole artifact to operate on. If the drawing is not there, none of the
downstream rows have anything to grade and the run has to fill the time with more planning.

So: after the planning prerequisites, put a rough complete composition with all required parts on
disk, then improve it. Use elapsed time against the actual allowed run time when allocating effort;
fractions of message count do not measure time remaining.

### Then build it from fewer, larger parts, not more small ones

Every node that checks a requirement hands you a reason to add something: one more section, one more
field, one more wrapper, one more callout, one more file. Add enough of those and the artifact stops
being the thing and starts being a diagram *about* the thing. The failure is invisible in a
requirements list — every requirement is still met — and it is the first thing a reader notices.

Three rules. They are about what the artifact is made of, not about how it is styled, so they hold for
prose, code, a spreadsheet, a deck, a drawing, a schema, a report.

1. **Something the reader is meant to follow end to end is one continuous thing.** If the request asks
   for a path, a flow, a pipeline, a chain of reasoning, a narrative thread, or a sequence of steps,
   build it as one unit from its start to its finish — not as a set of short pieces that happen to abut.
   A chain has a seam at every join, and a seam is visible: two pieces meeting end to end read as two
   pieces no matter how carefully the ends are fitted. Count them before you move on: **how many parts
   carry the through-line, against how many through-lines the request asked for.** One through-line,
   one part. Where the thing genuinely forks, that fork is a decision you make on purpose, not a place
   where two ends happen to meet.
2. **A container is justified only when its content cannot sit in place.** A box, a wrapper, a helper
   section, an appendix, an extra file, a panel — each one costs the reader a second place to look. Ask
   whether the content can live at the thing it belongs to. Judge by count, not by feel: **how many
   containers carry content, and how many content items the request named.** A container count in the
   twenties for a request that named a handful of things means the containers outnumber the information.
3. **Do not stack layers that reproduce the same thing.** One visible behaviour implemented as four
   stacked implementations, one message repeated in four sections, one value defined in four places —
   that multiplies the parts and adds a seam at every join. A stack earns its cost only when each layer
   does something the others cannot. If the top layer alone would read the same, the ones under it are
   ornament.

**The measured shape of this.** Two artifacts of one task, same model, same budget. One wrote
**12 continuous structures averaging 8.8 units of detail each, 10 content-bearing containers, 263
parts**. The other wrote **13 structures chopped into 52 parts (four stacked layers each, six of them
only 3 units long), 27 content-bearing containers, 336 parts**, and shipped a summary carrying **one**
entry where the first carried three. The second passed more requirements than the first — every named
item present, every criterion ticked, a summary that existed — and a blind panel put it last in nine of
ten readings, naming *pieces visibly overlapping where they meet* and *reads more like a diagram of the
thing than the thing*. More checking produced more parts; the parts are what the reader saw.

**The repair is subtraction, and it must be checked like any other repair.** Merging a chain into one
continuous unit and deleting an unjustified container are real repairs: re-read or re-render the changed
artifact and look at it, because fewer parts is not the same as a better artifact. Deleting the wrong
container is a subtraction that costs information.

### When the artifact has depth, projection is a decision, not an accident

A map, a room, a board, a field, a landscape, a 3D scene: anything where things sit on a surface and
recede. This section is the short version — `nodes/optional/design-projection` is the full rule, and
this node should not restate it in a different voice.

Decide the frame **once, before the first element**, name it in the plan, and hold it for everything:

- **Pick one.** Plan view, a fixed isometric, a flat elevation, a single camera. Name it.
- **Elements take the frame; they do not each pick their own.** Two objects in one projection beside a
  third in another is the most common way composed work reads as broken, and it is invisible in a
  coordinate list because every element is individually correct.
- **Depth order follows the frame, not the sort order.** If the frame says lower is nearer, size and
  shadow follow the same rule. When they disagree, the eye rejects it before the mind names why.
- **If you cannot hold one frame, use fewer elements in one frame** rather than more in two.

## This is not the end of the task

After writing, finish this row's real checkpoint and follow the next row in the selected workflow
table. Do not jump directly to delivery or output review. For a creative workflow, build-verify and
visual inspection precede independent output review. The reviewer receives the current artifact and
render; repairs require fresh verification. Record real reviews without inventing missing verdicts.

## Write the artifact, then say what you wrote

The file existing is not a fact anyone can check until you name it. Record the write itself:

```
wrote: <path>, <bytes>, <the tool's verified field>
serves: <which criterion ids this file answers>
```

Every requested output gets an entry - if the brief asked for two files and you wrote one, the list has
one entry and that gap is visible from here. `serves` is what stops an artifact from being graded
against nothing.

## Where this node ends

The next node is the row **below this one** in the workflow's node table — open the table, take that
row, and open its node. Do not stop here because the artifact exists or the page was read: a page read
and not acted on is not progress.

## Checkpoint before you leave this node

Append one block to the mission file — the same file every node writes to, never a second one:

```markdown
- [x] <this node's number in the workflow table> <this node's name>
did: <what you actually did, in one sentence>
saw: <what you observed, not what you expect>
gap: <what is still open, or "none">
```

Take the number and name from the workflow's node table, since the same node sits at a different
number in different workflows. Append with `patch` using a unique complete previous record, never
a shared final line, so earlier records are never truncated: `write_file` refuses to overwrite a
file it has not just read, and an overwrite is how a run loses every record above it.
See `nodes/required/checkpoint/guide.md` for the full rule.
