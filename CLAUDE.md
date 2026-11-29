# demo-bellairs-cse

A step-by-step jPipe tutorial: each `step_NN/` folder is one stage of the demo, and the
README walks through them. Readers use `main` directly.

## Branches

**Main-only.** There is no `dev` branch: work branches are cut from `main` and come back
through a pull request into `main`.

## Toolchain

- jPipe compiler 4.1 (`jpipe process -f JSON|SVG|PYTHON`), jPipe Runner 4.6
  (`requirements.txt`), GitHub Action `jpipe-mcscert/jpipe-ci-actions`.
- After editing a `.jd` file, recompile its JSON and SVG (the commands are in comments in
  each `.jd`), and check each library with
  `jpipe-runner --strict -l steps/<model>.py <model>.json` from its step folder.
- Expected verdicts: step 2 passes, step 4 **fails** on accuracy (the point of that step),
  step 5 passes.
- The screenshots (`step_03/*.png`, `step_04/failure.png`, `step_05/valid.png`) come from
  real pull requests and are taken by hand.
