# Handover: what is left when the goal is met

Written down so it is not lost, and so it can be rolled back like anything else in this repository.

## When the goal passes, keep one plugin tree

Today the same plugin is materialised in three load paths, because Hermes resolves `plugins.enabled`
per profile and each profile reads its own `<home>/plugins`:

    plugins/ctt/.hermes-plugin                        (default profile)
    profiles/bmcttsol/plugins/ctt/.hermes-plugin      (the CTT benchmark arm)
    profiles/bmnonectsol/plugins/ctt/.hermes-plugin   (the no-CTT control arm)

When the goal is finished - all four conditions, including the CTT-on-itself improvement - the extra
two copies go, and `plugins/ctt/.hermes-plugin` is the only tree kept. The benchmark profiles are
scaffolding for this exercise, not part of the deliverable, and a single tree is what a reader of the
repository should find.

Before deleting, in this order:

1. freeze the two profile copies into `frozen/<sha>/` so the exact bytes any round ran against are
   recoverable;
2. delete `profiles/bmcttsol/plugins/ctt/` and `profiles/bmnonectsol/plugins/ctt/`;
3. drop `ctt/.hermes-plugin` from those two profiles' `plugins.enabled`, so neither profile tries to
   load a plugin whose directory is gone;
4. confirm the default profile still loads: the note probe in `docs/install-notes.md` must print the text
   written by the code in `plugins/ctt/.hermes-plugin/ctt_runtime.py`.

Nothing in step 1-4 touches the source checkout, so a rollback is `git revert` plus copying the frozen
bundle back.
