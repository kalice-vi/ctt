"""CTT plugin entry point: registration only.

This file is the seam between Hermes and a plugin that is now markdown. Everything that used to
decide, gate, checkpoint or nudge is gone; what a run gets is a skill and a catalogue of nodes, and
the model walks them.

The registration surface stays, because Hermes loads a plugin by calling `register(ctx)` from this
module. `bootstrap()` stays too: Hermes reads it as the text it puts in front of the model, so it is
the one place where the plugin can say what CTT is without any code at all.

Two things are deliberately not here any more:

- the hook set (`pre_llm_call`, `subagent_start`, `pre_tool_call`, `post_tool_call`,
  `transform_tool_result`, `pre_verify`) - each existed to steer a run that a node can now steer
  directly, and a hook the model cannot outvote was the part that made the plugin unmeasurable;
- the tools (`ctt_workflow`, `ctt_task`, `ctt_context`) - a tool call is a step the walk has to take,
  and a walk written in markdown needs no tool to be a step.

`register` therefore registers nothing. It exists because the host requires the surface, and it stays
a no-op on purpose: adding a hook back is a decision to be argued from a measurement, not a reflex.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def register(ctx):
    """Hermes calls this once at load. Nothing is registered: the plugin is guidance, not machinery.

    Kept as a real function taking `ctx`, so the loader finds the surface it looks for and a reader
    can see that the emptiness is deliberate rather than a missing registration.
    """
    return None


def bootstrap():
    """The text Hermes puts in front of the model. This is the whole plugin now."""
    return f"""CTT (Complete The Tasks) - guidance, not machinery.

Nothing in this plugin decides anything. There is no runtime state to satisfy, no tool that must be
called, no gate that can refuse. The work is a walk through markdown, and the model is the one
walking it.

When to use it: anything that writes or changes a file, produces an artifact someone will look at, or
cannot be answered in one reply. Ordinary conversation and one-line questions are answered directly.

How: load the skill `ctt-3tier`, choose one of the three branch files, choose one workflow inside it,
then open that workflow's node table and walk it one node at a time, checkpointing into a single
mission file. The catalogue it points at ships with the skill.

Skill: {(HERE / 'skills/ctt-3tier/SKILL.md').as_posix()}
Catalogue: {(HERE / 'md-catalog').as_posix()}
"""
