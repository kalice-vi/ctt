"""An arm that exits cleanly having produced nothing must say why.

`returncode: 0` with `artifact: null` is one value for a crash, a silent no-op, and an arm that
stopped to ask the operator something. Round 62's village-superpowers exited 0 in 23.75 seconds
having written no file, and the receipt that resulted is why `equal-comparison` was reported as
failed without anyone being able to say what happened: the stdout was a question, addressed to a
human who is not present in a one-shot run.

An independent process review had already flagged the schema gap - "the schema does not
distinguish a clean exit from a produced deliverable". These tests pin the one cause that actually
occurred, using the real text from that run.
"""

import importlib.util
import pathlib
import sys

MODULE = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "run_arm.py"

REAL_STDOUT = (
    "I'll keep the map self-contained and game-readable, with a winding central lane tying the "
    "named locations together. Two fitting art directions are a warm storybook parchment-and-ink "
    "look, or a richer painted-forest palette with stone paths and lantern glow; I recommend the "
    "latter for clearer terrain, depth, and navigation at RPG scale. Which direction would you "
    "prefer? If you'd rather I just dive in, say so.\n\n"
    "Which art direction should I use: warm storybook parchment-and-ink, or the richer forest "
    "palette with stone paths and lantern glow?\n"
)


def _run_arm():
    spec = importlib.util.spec_from_file_location("run_arm_under_test", MODULE)
    module = importlib.util.module_from_spec(spec)
    argv = sys.argv
    sys.argv = ["run_arm.py", "--help"]
    try:
        spec.loader.exec_module(module)
    except SystemExit:
        pass
    finally:
        sys.argv = argv
    return module


def test_the_real_round_62_output_is_classified_as_a_question():
    module = _run_arm()

    assert module._absent_reason(REAL_STDOUT) == "asked_a_question_instead_of_working"


def test_a_normal_run_is_not_mistaken_for_a_question():
    module = _run_arm()

    assert module._absent_reason("Created: village.svg") == "no_artifact_written"


def test_an_empty_output_is_not_invented_as_a_question():
    module = _run_arm()

    assert module._absent_reason("") == "no_artifact_written"
    assert module._absent_reason(None) == "no_artifact_written"
