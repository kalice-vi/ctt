# r532 stopped at row 5: the part-count rule could not fix a seam

`--max-turns 320 --run-budget 9000` · killed at **4,925 s (55 %)** after **5 of 10 rows**

## Why it was stopped

This run had the part-count rules (`cc89ad0`, `d3f9166`, `c17ef74` landed mid-run) and none of the
rebuild permission. It measured clean and judged unchanged:

| observation | value |
|---|---|
| renders produced | 10 |
| wide strokes | **17 → 21** (it added routes, did not merge any) |
| rounded rectangles carrying words | 27 → 11 → 10 |
| inspector grade on seams | **3/5 at preview 5, 3/5 at preview 8** |
| seams named by the reader | 5, then 3 at the same severity |

So the count that the rule optimised — sub-paths per stroke — stayed perfect at 1.00 the whole time,
while the count that describes the reader's experience went the wrong way. The artifact was spreading
into *more* separate strokes, not fewer, and no node in the catalog it was running gave it permission
to rebuild the path layer as one network.

Two of the three rules worked: word-carrying frames fell from 27 to 10, and every stroke was a single
unbroken element. The third failure is the one that decides the picture, and it is structural.

## What this run establishes

A workflow that can only add will keep adding even when its own measurements say the addition is not
working. The run had the number (`21 wide strokes`), had the reader's words (an inspector naming seams),
and still could not act on either, because the only repair the catalog offered it was another edit to
one of the pieces.

The rebuild permission added afterwards (`ecddf92`) is the missing half, and r533 is the test of it.

## Honest state of this record

This is a **partial run**, not a completed one: 5 of 10 rows, no receipt, no delivery, no panel. It is
evidence about a rule, not a score for a round, and it must not be counted as one.
