"""The motion measurement must be labelled, and must name what moves.

Both halves are here because both went wrong in the same round. A reviewer opened the CTT
pelican, read `document.getAnimations()`, got 0, and graded `animated-really-moves` failed - but
the browser had reported `prefers-reduced-motion: reduce`, and the artifact's stylesheet ends
with `@media(prefers-reduced-motion:reduce){.spin,.crank,.rider,.legs{animation:none}}`. Under
`no-preference` the same file runs 5 animations. An unlabelled zero cannot tell compliance from
a dead file.

The second half is containment. The committed relation is "animated parts are exactly the wheel
spokes and crank; frame and rider stay still". A running count cannot see the difference between
three wheels-and-crank animations and three wheels-and-crank plus a rider that bobs, and the CTT
artifact is the second one: `.rider{animation:bob 1.2s ease-in-out infinite}` with
`@keyframes bob{0%,100%{translateY(0)}50%{translateY(-2px)}}`. Both comparators animate only
wheels and crank.

The measurements below are the collected values from the real artifacts, not fixtures.
"""

import importlib.util
import pathlib

MODULE = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "measure_artifact.py"


def _mod():
    spec = importlib.util.spec_from_file_location("measure_motion_under_test", MODULE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _item(anim, cls):
    return {"anim": anim, "tag": "g", "id": None, "cls": cls}


# round61/runs/pelican-ctt/pelican.svg, collected under prefers-reduced-motion: no-preference
CTT = {"media": "no-preference", "total": 5, "running": 5, "items": [
    _item("roll", "spin"), _item("roll", "spin"), _item("roll", "crank"),
    _item("bob", "rider"), _item("pedal", "legs")]}

# round61/runs/pelican-none/pelican.svg, same conditions
NONE = {"media": "no-preference", "total": 3, "running": 3, "items": [
    _item("roll", "wheel rear"), _item("roll", "wheel front"), _item("roll", "crank")]}

# round61/runs/pelican-superpowers/pelican.svg, same conditions
SUPERPOWERS = {"media": "no-preference", "total": 4, "running": 4, "items": [
    _item("spin", "rolling"), _item("spin", "rolling"), _item("spin", "crank"), _item("spin", "crank")]}


def test_the_zero_that_was_graded_a_failure_was_the_reduce_branch():
    m = _mod()

    assert m.classify("reduce", 0) == "static-by-preference"
    assert m.classify("no-preference", 5) == "animated"
    assert m.classify("no-preference", 0) == "static"


def test_an_unlabelled_measurement_is_refused_rather_than_assumed():
    m = _mod()

    try:
        m.classify("", 5)
    except ValueError:
        return
    raise AssertionError("a measurement with no stated preference must not be classified")


def test_the_ctt_artifact_animates():
    m = _mod()

    assert m.summarize("pelican.svg", CTT)["class"] == "animated"


def test_only_the_ctt_artifact_moves_its_rider():
    m = _mod()

    ctt = m.summarize("pelican-ctt.svg", CTT)
    none = m.summarize("pelican-none.svg", NONE)
    sup = m.summarize("pelican-superpowers.svg", SUPERPOWERS)

    assert ctt["containment_violations"], "the rider bob must be reported as moving"
    assert not none["containment_violations"]
    assert not sup["containment_violations"]
    # and the violation is named, not just counted
    assert any("rider" in v for v in ctt["containment_violations"])


def test_the_comparators_animate_the_right_parts():
    m = _mod()

    for measurement in (NONE, SUPERPOWERS):
        violations, allowed = m.containment(measurement)
        assert violations == []
        assert allowed, "wheels and crank must be recognised as the permitted animated parts"


# --------------------------------------------------------------------------------------------------
# Framing. Measured on round 64: eight of nine artifacts carry no width/height and scale to the
# container; city-ctt carries width="1200" height="800", renders at its natural size in a 654x535
# viewport, and shows a reader the top-left corner only. The geometry was correct inside the
# viewBox, so a viewBox-based check found nothing - 102% filled.
# --------------------------------------------------------------------------------------------------

def _frame(w_attr, h_attr, rendered, viewport):
    return {"width_attr": w_attr, "height_attr": h_attr,
            "rendered": {"w": rendered[0], "h": rendered[1]},
            "viewport": {"w": viewport[0], "h": viewport[1]}}


def test_the_measured_round_64_artifacts_are_classified_by_framing():
    m = _mod()

    assert m.framing(_frame("1200", "800", (1200, 800), (654, 535))) == "cropped"
    assert m.framing(_frame(None, None, (654, 535), (654, 535))) == "fits"
    assert m.framing(_frame(None, None, (1200, 800), (1200, 800))) == "fits"


def test_the_crop_names_its_cause():
    m = _mod()

    assert m.framing_cause(_frame("1200", "800", (1200, 800), (654, 535))) == "width='1200'"
    assert m.framing_cause(_frame(None, None, (654, 535), (654, 535))) == ""


def test_a_framing_measurement_without_sizes_is_refused_not_guessed():
    m = _mod()

    for bad in ({}, {"viewport": {"w": 654, "h": 535}}, {"rendered": {"w": 1200, "h": 800}}):
        try:
            m.framing(bad)
        except ValueError:
            continue
        raise AssertionError("a framing measurement needs both sizes: %r" % (bad,))


def test_a_motion_only_measurement_is_not_given_a_framing_verdict():
    m = _mod()

    summary = m.summarize("pelican.svg", CTT)

    assert "framing" not in summary, "a motion measurement says nothing about visibility"
    assert summary["class"] == "animated"
