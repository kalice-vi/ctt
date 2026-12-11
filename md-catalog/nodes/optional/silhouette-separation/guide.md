# Making two things that touch still read as two things

A limb against a frame. A handle against a wall it is bolted to. A wing on the bar it grips. A mast
against a sail. In each case the shapes overlap on purpose, and in each case a reader can either see
two objects or see one welded assembly. Which one they see is not decided by the geometry — it is
decided by whether the two shapes differ along any axis the eye uses to split them.

Measured across five artifacts in one round: every one of them got the contact geometrically right,
and four of the five were read by an independent judge as one object. The measurements passed. The
pictures failed.

## 1. Name the axis on which the two shapes are identical

Before you draw either shape, list the properties they will share:

```
shared: colour, stroke weight, stroke colour, fill value, direction of travel, width
```

If three or more of those match, the shapes are the same object to a reader and no amount of correct
positioning changes that. This is the whole failure:

> measured, one artifact: the leg and the frame's down tube were the same colour, the same stroke
> weight, the same stroke colour, and ran within a few degrees of parallel. The judge described the
> region without naming either object as *"a diagonal structural bar"* and could not distinguish a
> drawing with an articulated limb from a drawing where the limb was metal.

## 2. Break at least three of them, and break them in different ways

Each lever below changes a different axis. Three is the minimum because two can collapse — a value
change and a width change both vanish at small display sizes if the shapes are near-parallel.

| axis | how to break it | what the reader does with it |
|---|---|---|
| **value** | one shape a full step lighter or darker than the other | separates the fills at any size |
| **outline** | one shape stroked in a warmer or darker tone than the other | separates the edges where fills meet |
| **width** | taper the limb, leave the structure constant | breaks parallel runs, gives direction |
| **texture** | feathers, grain, hatching, a highlight line on one and not the other | tells organic from manufactured |
| **angle** | the limb's axis crosses the structure's axis at 20° or more | creates a visible crossing rather than a shared edge |
| **occlusion** | cast shadow where the limb passes in front | assigns a layer, and a layer is two objects |

**The check:** write the list of axes you broke and the specific value for each. `value: limb
#8B6F47 against frame #2F4F4F` is a decision. `made it slightly different` is not, and it will not
survive contact with the drawing.

## 3. The crossing point is the whole test

Look at the single region where the two shapes meet, not at the artifact. Close your eyes to
everything else and ask: at this point, what tells me there are two things?

Measured, the answer that means failure is: *nothing, I know there are two things because I know what
this is a picture of.* That is knowledge of the subject, not evidence in the picture. A reader without
that knowledge sees one shape.

**The check:** describe the crossing region in words without naming either object. Then ask whether
that description is also true of a drawing where the two are a single welded piece.

> fails: *"a diagonal bar runs up to the joint and stops"* — equally true of the welded version
> passes: *"a warm-brown tapered form crosses a cold-teal constant-width bar at about thirty degrees,
> and the brown form's outline continues unbroken across the bar's edge"* — false of the welded version

If your description is true of both, you measured position and not readability.

## 4. Angle beats colour at display size

Value and outline separation both fail when the artifact is scaled down, because at small sizes the
strokes merge and the fills become a few pixels. Angle does not fail: two shapes crossing at 30° stay
two shapes in a 40-pixel thumbnail, and two shapes running parallel merge regardless of their colours.

So when the composition allows it, make the two shapes cross rather than run alongside. If the pose
forces them parallel — a limb that must be roughly vertical beside a vertical frame member — that is
not a drawing problem to solve with shading, it is a pose to change: bend the limb, offset the
structure, or move the contact point so the axes differ.

**The check:** measure the angle between the two shapes' principal axes at the crossing. Below 20°,
they will merge at small display sizes no matter what you do to their colours. Change the pose.

## 5. When the reader has to be told, the drawing has failed

The last resort is a caption, a callout, or a label that says what the shape is. If you are reaching
for one, the separation is not in the artifact.

**The check:** cover the labels. Does the picture still read? If removing text changes the reading,
the text was carrying the separation and the shapes were never separated.

## Where this node ends

It is a technique, not a gate. `limb-anatomy` decides whether a figure has limbs; this decides whether
those limbs are visible as limbs against what surrounds them. Neither judges whether the result is
good — that belongs to `design-visual` and `review-visual`.

## Checkpoint before you leave this node

```markdown
- [x] <this node's number> <name>
did: separated <n> contact pairs, breaking <n> axes each (values listed)
saw: the description-without-naming test for the worst pair, and whether it distinguishes welded from drawn
gap: <pairs still reading as one object, or "none">
```
