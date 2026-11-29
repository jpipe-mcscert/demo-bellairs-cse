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
  each `.jd`), and run each model with
  `jpipe-runner --strict -l steps/steps.py <model>.json` from its step folder.
- **One step library per step folder, `steps/steps.py`**, which implements every model
  of the step (the runner leaves out the ids a model does not have). Comment banners
  separate what is shared from what belongs to each model or composition. A folder is
  self-contained: a library is not reused from another step, since the paths it observes
  are relative to its file.
- Step 5: the shared "Model is available" step binds the element `final` refines, and
  runs as a cross-check, a `V06W` warning, so `final` is checked **without** `--strict`.
  `fair:s` and `performant:s` name their model with `Produced(by=...)`, or they would
  receive it from two supporters (`V13E`).
- The workflows run only the top composition of each step (`deployable`, `final`).
- Expected verdicts: step 2 passes; step 4: `fair` passes, `performant` and `deployable`
  **fail** on accuracy (the point of that step); step 5: everything passes, `final`
  with one `V06W` warning.
- The screenshots (`step_03/*.png`, `step_04/failure.png`, `step_05/valid.png`) come from
  real pull requests and are taken by hand.
