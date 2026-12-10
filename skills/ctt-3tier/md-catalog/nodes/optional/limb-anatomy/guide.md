# A limb that carries weight, and how to draw one that does

Fold a sheet of paper into a tube and it holds weight. Fold it into a flat strip and it buckles. Every
limb on a figure — a leg, an arm, a neck, a tail, a trunk, a tentacle — is a tube, and the reason drawn
figures look wrong is almost never the proportions. It is that the limb was drawn as a strip.

Read this when a figure has to support something, reach something, or push against something. The
technique is four decisions, made in this order, before any path is drawn.

## 1. Decide what the limb is a chain of, and name the joints

A limb is not one shape between two points. It is a chain of two or three segments with named joints
between them, and the joints are what the eye reads.

```
chain:  root → joint A → joint B → joint C → contact
```

Write the chain down before you draw it. A leg is `hip → knee → ankle → foot`. A wing is
`shoulder → elbow → wrist → hand`. A neck is `skull base → two or three vertebrae → chest`. If you
cannot name the joints, you are about to draw a strip, and a strip cannot be posed.

**The check:** read your chain back. Every arrow is a place the limb changes direction, and every one
of those is a place you will draw a joint marker later. A chain with no interior joints is a strip.

## 2. Give the root the weight, not the contact

The heaviest end of a limb is the end attached to the body. The end that touches something is the
thinnest. This is true of every limb on every creature and it is the single fastest way to make one
read as biological rather than structural:

```
width at root : width at contact  ≈  2.5 : 1   to   4 : 1
```

*Measured against the alternative:* a limb drawn at a constant width, or one that thickens toward the
contact, reads as a strut. In two independent reviews of the same artifact, the reviewers did not say
"the leg is the wrong shape" — they said the leg **was the frame's down tube**. Same colour, same
width, same shading, and the taper was the one difference nobody had drawn.

**The check:** measure the width at the root and at the contact. The ratio is between 2.5 and 4. If it
is near 1, the limb is a strut. If it is above 5, the contact reads as a needle.

## 3. Bend it the way the joint moves, and never the way it doesn't

Every joint has one axis and a direction it does not travel. Draw the bend that joint actually has:

- **Knee:** flexes one way, and there is a **knee cap** at the front that the bend wraps around. A leg
  with no cap on the bend reads as a pipe with a crease.
- **Elbow:** flexes one way, and the forearm crosses *in front of* the upper arm when it bends. An
  elbow that bends the other direction is the most common single error in drawn figures.
- **Ankle:** the foot stays roughly level while the leg changes angle. A foot that rotates with the
  shin reads as a hoof.
- **Wrist:** bends in two axes, and the hand's mass hangs from it rather than continuing the line.

**The check:** find the bend in your limb and ask which side the joint's point is on. Then look at the
figure's forward direction. A knee pointing backward, or an elbow pointing forward, means the chain was
drawn as a line rather than as a joint.

## 4. Separate the limb from what it stands on, by at least three of these

This is the check that matters when the limb overlaps a structure, and it is where the measured failure
happened. Two things that are both grey, both the same width, and both outlined the same way **are the
same thing** to a reader, no matter what you intended.

Make the limb differ in at least three ways:

| lever | do this |
|---|---|
| **width** | taper it, per step 2 — the structure does not taper |
| **value** | limb one step lighter or darker than the structure it crosses |
| **outline** | limb gets a stroke in a warmer/darker tone; the structure's stroke stays neutral |
| **texture** | feathers, fur, scales, wrinkles, a highlight down the length — the structure is smooth |
| **silhouette** | the limb's outline breaks the structure's outline at the crossing, never runs parallel to it |
| **occlusion edge** | where the limb passes in front, a contact shadow under it establishes the layer |

**The check, and it is the one that decides the row.** Describe the region in words without naming
either object. If your description is true of both the correct picture and the broken one, you are
measuring position instead of readability, and the criterion will pass an artifact that reads as a
welded assembly.

> Wrong: *"the limb overlaps the structure by at least 6 px."* True of the good picture and the bad one.
> Right: *"at the crossing, the limb is visibly thinner than the structure, carries a feather texture,
> and its outline crosses the structure's outline at an angle."* False of the bad picture.

## 5. Draw the contact as a contact, not as an approach

A limb that is *supposed* to hold something, and merely comes near it, is the most common defect in
generated figures and it survives every positional check. Six pixels of gap measures as touching and
reads as not touching.

- **Wrap, or overlap, or clamp.** The end of the limb should visibly change shape around what it holds:
  curved around a bar, closed over an edge, flattened against a surface.
- **Contact shadow under the join**, not under the limb generally.
- **The held thing does not pass through the limb.** An intersection is not a grip; it is two shapes
  in the same place.

**The check:** cover the joint with your thumb and look at both halves. The half that is the limb
should end in a shape made for the thing it holds. If it ends in a plain blunt end next to the object,
it approaches rather than holds.

## Where this node ends

It is a technique, not a gate. It does not decide whether the figure is good; it decides whether the
figure has limbs at all, in the sense a reader uses the word. The aesthetic judgement belongs to
`design-visual` and `review-visual`.

## Checkpoint before you leave this node

```markdown
- [x] <this node's number> <name>
did: drew <n> limbs as chains of <n> joints, tapering <ratio>:1 from root to contact
saw: <the description-without-naming test, and what it distinguished>
gap: <limbs still reading as structure, or "none">
```
