#!/usr/bin/env python3
"""Check an SVG artifact against the properties its brief states, without a model in the loop.

Every check here is a fact about the file, not a judgement about the picture. That split matters for the
bench: a blind panel grades whether the thing looks right, and this grades whether it is the thing it
claims to be. A run can fail either independently, and mixing them lets a readable-but-invalid file look
like a craft problem.

Checks, each of which is a rule a brief actually states:

  parse              the file is well-formed XML
  single_root        exactly one <svg> root
  viewbox            viewBox present and non-degenerate
  no_raster          no <image>, no data: URIs (a traced bitmap is not a vector drawing)
  no_external        no external font/script/network reference - the file must open offline
  vector_shapes      at least a few real drawing primitives, not one path pretending to be art
  animation          animated briefs only: SMIL or CSS animation present, with >= 2 distinct targets
  animation_coherent animated briefs only: no <animate> targeting a missing id; every CSS animation-name
                     used is defined

The coherence checks are the ones that catch a real class of defect: an <animate> whose href points at an
id the file does not contain is an animation that silently does nothing, and the file still renders, still
looks plausible in a still frame, and is not animated.

Usage:
    python scripts/check_svg.py path/to/x.svg --animated
"""
import argparse
import json
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

SVG = "{http://www.w3.org/2000/svg}"
PRIMITIVES = ("path", "rect", "circle", "ellipse", "polygon", "polyline", "line")


def text_of(el) -> str:
    return el.text or ""


def check(path: pathlib.Path, animated: bool) -> dict:
    raw = path.read_text(encoding="utf-8", errors="replace")
    findings: dict[str, object] = {"file": str(path), "bytes": len(raw.encode())}

    try:
        root = ET.fromstring(raw)
        findings["parse"] = True
    except ET.ParseError as exc:
        findings["parse"] = f"ParseError: {exc}"
        return findings

    findings["single_root"] = root.tag == f"{SVG}svg"

    vb = root.get("viewBox") or ""
    parts = [p for p in re.split(r"[ ,]+", vb.strip()) if p]
    ok_vb = len(parts) == 4
    if ok_vb:
        try:
            w, h = float(parts[2]), float(parts[3])
            ok_vb = w > 0 and h > 0
        except ValueError:
            ok_vb = False
    findings["viewbox"] = vb if ok_vb else f"bad viewBox {vb!r}"

    tags = [el.tag.replace(SVG, "") for el in root.iter()]
    counts = {t: tags.count(t) for t in sorted(set(tags))}
    findings["elements"] = {k: v for k, v in counts.items() if v}

    findings["no_raster"] = not counts.get("image") and "data:image" not in raw
    external = re.findall(r'(?:href|src)\s*=\s*"((?:https?:)?//[^"]*|[^"#][^"]*\.(?:woff2?|ttf|css|js))"', raw)
    findings["no_external"] = not external
    if external:
        findings["external_refs"] = external[:5]

    drawn = sum(int(counts.get(t, 0) or 0) for t in PRIMITIVES)
    findings["vector_shapes"] = drawn

    if animated:
        smil = [el for el in root.iter() if el.tag.replace(SVG, "") in
                ("animate", "animateTransform", "animateMotion", "set")]
        css_anims = set(re.findall(r"@keyframes\s+([\w-]+)", raw))
        # `animation: none` is a valid declaration and not an animation; counting it as an undefined
        # animation-name fails a correct file.
        used_anims = {n for n in re.findall(r"animation(?:-name)?\s*:\s*([\w-]+)", raw)
                      if n.lower() != "none"}

        # What counts is how many elements actually end up animated, not how many selector strings the
        # stylesheet mentions: two circles sharing one class are two moving parts, and a target count
        # that says 1 rejects a correct file.
        # Two SMIL styles, and both are ordinary: an animation may name its target with href, or it may
        # be nested inside the element it animates and name nothing. Counting only the href form read
        # three correct pelican files as having zero animated parts.
        parents = {child: parent for parent in root.iter() for child in parent}
        targets = set()
        for el in smil:
            named = False
            for attr in ("href", "{http://www.w3.org/1999/xlink}href"):
                v = el.get(attr)
                if v and v.startswith("#"):
                    targets.add(v[1:])
                    named = True
            if not named:
                holder = parents.get(el)
                if holder is not None:
                    hid = holder.get("id")
                    targets.add(hid if hid else f"nested{len(targets)}")
        # Class-selector rules carry the declaration, in the form `.name { ... animation: kf ... }`.
        # Any rule that sets an animation makes every element wearing that class a moving part,
        # whichever keyframe it names, so the class is collected from the rule rather than matched
        # against each keyframe name.
        animated_classes = set()
        for m in re.finditer(r"\.([\w-]+)[^{}]*\{([^}]*)\}", raw):
            if re.search(r"animation(?:-name)?\s*:\s*(?!none)", m.group(2)):
                animated_classes.add(m.group(1))
        for el in root.iter():
            anim = el.get("style") or ""
            if "animation" in anim:
                targets.add(el.get("id") or "?")
            cls = (el.get("class") or "").split()
            if any(c in animated_classes for c in cls):
                targets.add(el.get("id") or f"el{len(targets)}")

        findings["animation"] = {
            "smil": len(smil),
            "keyframes": sorted(css_anims),
            "used_names": sorted(used_anims),
            "distinct_targets": len(targets),
        }
        findings["animation_present"] = bool(smil) or bool(css_anims and used_anims)
        findings["animation_multiple_targets"] = len(targets) >= 2

        # Coherence: an animate pointing at an id the document does not have is a silent no-op.
        ids = {el.get("id") for el in root.iter() if el.get("id")}
        # Only ids that came from the document can dangle. Class-driven targets get a positional label
        # of my own invention, and checking that label against the document reported three phantom
        # dangling references on a file whose animation was correct.
        dangling = sorted(t for t in targets
                          if t and not t.startswith(("el", "nested")) and t not in ids)
        undefined = sorted(used_anims - css_anims)
        findings["animation_coherent"] = not dangling and not undefined
        if dangling:
            findings["dangling_animation_targets"] = dangling
        if undefined:
            findings["undefined_animation_names"] = undefined

    return findings


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("svg")
    ap.add_argument("--animated", action="store_true")
    ap.add_argument("--min-shapes", type=int, default=6)
    args = ap.parse_args(argv[1:])

    p = pathlib.Path(args.svg)
    if not p.exists():
        print(f"no such file: {p}", file=sys.stderr)
        return 2

    f = check(p, args.animated)
    print(json.dumps(f, indent=2))

    problems = []
    if f.get("parse") is not True:
        problems.append(f"parse: {f.get('parse')}")
    if not f.get("single_root"):
        problems.append("root element is not <svg>")
    if not isinstance(f.get("viewbox"), str) and not f.get("viewbox"):
        pass
    if "bad viewBox" in str(f.get("viewbox")):
        problems.append(str(f["viewbox"]))
    if not f.get("no_raster"):
        problems.append("raster content present (<image> or data: URI)")
    if not f.get("no_external"):
        problems.append(f"external references: {f.get('external_refs')}")
    if f.get("vector_shapes", 0) < args.min_shapes:
        problems.append(f"only {f.get('vector_shapes')} drawing primitives")
    if args.animated:
        if not f.get("animation_present"):
            problems.append("no SMIL or CSS animation")
        if not f.get("animation_multiple_targets"):
            problems.append("animation touches fewer than 2 targets")
        if not f.get("animation_coherent"):
            problems.append(f"incoherent animation: dangling={f.get('dangling_animation_targets')} "
                            f"undefined={f.get('undefined_animation_names')}")

    print()
    if problems:
        print(f"FAIL ({len(problems)}):")
        for x in problems:
            print(f"  - {x}")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
