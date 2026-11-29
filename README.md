# JPipe - Barbados Edition

## How to install?

- compiler & execution environment on Mac OS
```
$ brew tap jpipe-mcscert/mcscert
$ brew install jpipe jpipe-runner
```

- compiler & execution environment on Ubuntu
```
$ sudo add-apt-repository ppa:mcscert/ppa
$ sudo apt update
$ sudo apt install jpipe jpipe-runner
```

- compiler on Windows, with [Scoop](https://scoop.sh)
```
> scoop bucket add mcscert https://github.com/jpipe-mcscert/scoop-mcscert
> scoop install mcscert/jpipe
```

- execution environment, anywhere (Python 3.11 or later), in a virtual environment
```
$ python3 -m venv .venv
$ source .venv/bin/activate
$ pip install -r requirements.txt
```

This demo uses the jPipe compiler 4.1 and jPipe Runner 4.6. Drawing diagrams also needs [Graphviz](https://graphviz.org/download/)'s `dot` program.

More information about installation: [https://www.jpipe.org/tutorials/install/](https://www.jpipe.org/tutorials/install/)

- VS Code plugin
  - https://marketplace.visualstudio.com/items?itemName=mcscert.jpipe-extension

## Step 1: My first justification model

- Code folder: `step_01`

Our objective here is to write our first justification model for an emotion detection classifier. We're looking for a performant model, and based on the state of the art, we define performance as _accuracy > .85_.

```
justification performant {
	conclusion c is "My model is performant"

	strategy s   is "Accuracy is greater than 85"
	s supports c

	evidence e1  is "Model is available"
	e1 supports s

	evidence e2  is "Test dataset is available"
	e2 supports s
}
```

This justification can be compiled into a graphical representation:

```
step_01 $ jpipe process -m performant -i performant.jd -f SVG \
                -o performant.svg
```

<div align="center">

![](step_01/performant.svg)

</div>

## Step 2: Executing a justification

- Code folder: `step_02`

Our objective is to validate the claim we just made based on the evidence we can exhibit to support it. to do so, we need to provide code supporting:
1. checking that the model is available
2. checking that the test dataset is available
3. measuring the accuracy and validating it is greater than 0.85

**We will of course mock all these steps for the sake of the demo**

First step is to export the justification model into a JSON representation, so that it does not require the compiler anymore.

```
step_02 $ jpipe process -m performant -i performant.jd -f JSON \
                -o performant.json
```

Second step is to link all relevant nodes to executable code, in a _step library_, `steps/steps.py`. The compiler can generate a code skeleton to accelerate this (we do not specify an output file with `-o` to avoid erasing the existing demo implementation).

```
step_02 $ jpipe process -m performant -i performant.jd -f PYTHON
```

Each step is a Python function, decorated with the kind of element it implements (`@evidence`, `@strategy`) and the id of that element. A step returns an _outcome_: `Pass(...)` when its check holds, carrying the values it produces, or `Fail(reason)` when it does not.

We mock the real world with a JSON file, `steps/mocks.json`. It holds the facts the evidence observes, and the accuracy that evaluating the model on the test dataset would compute:

```json
{
    "model_file":   "https://huggingface.co/boltuix/bert-emotion",
    "test_dataset": "tests.csv",
    "accuracy":     0.92
}
```

Let's look at the pieces of evidence. Evidence is where the argument touches the world: each one
  - declares the artifacts it _observes_ (here, values read from `mocks.json`, relative to the step library), which the runner passes as parameters;
  - _produces_ values (_e.g._, `model`, `dataset`) for the steps it supports;
  - returns `Pass` or `Fail`, with the reason of the failure.

```python
@evidence("performant:e1",
          observes={"model_file": JsonValue("mocks.json", "/model_file")},
          produces=["model"])
def model_is_available(model_file: str) -> Outcome:
    """[evidence] Model is available"""
    time.sleep(2)  # We're pretending to download the model
    if model_file.startswith("https"):
        return Pass(model=model_file)
    return Fail(f"{model_file} is not a downloadable model")


@evidence("performant:e2",
          observes={"dataset_file": JsonValue("mocks.json", "/test_dataset")},
          produces=["dataset"])
def test_dataset_is_available(dataset_file: str) -> Outcome:
    """[evidence] Test dataset is available"""
    time.sleep(3)  # We're pretending to load the dataset
    if dataset_file.endswith(".csv"):
        return Pass(dataset=dataset_file)
    return Fail(f"{dataset_file} is not a CSV dataset")
```

The strategy _consumes_ the values produced by the pieces of evidence supporting it. These values are passed as parameters to the function. The accuracy is not observed: the strategy computes it, by running the model on the test dataset. The `evaluate` helper mocks that computation, reading the accuracy from `mocks.json` instead. A strategy can also produce values, even if it's not the case here.

```python
def evaluate(model: str, dataset: str) -> float:
    """The accuracy of the model on the dataset.

    It should run the model on each sample of the dataset. For the sake of the demo, it
    reads the accuracy from mocks.json instead.
    """
    time.sleep(2)  # We're pretending to evaluate the model on the dataset
    mocks = json.loads(MOCKS.read_text(encoding="utf-8"))
    return mocks["accuracy"]


@strategy("performant:s", consumes=["model", "dataset"])
def accuracy_is_greater_than_85(model: str, dataset: str) -> Outcome:
    """[strategy] Accuracy is greater than 85"""
    accuracy = evaluate(model, dataset)
    if accuracy > THRESHOLD:
        return Pass()
    return Fail(f"{model} reaches an accuracy of {accuracy} on {dataset}, "
                f"not more than {THRESHOLD}")
```

The conclusion has no step: the runner concludes it from what supports it.

We can now execute the claim using the `jpipe-runner` command.

```
step_02 $ jpipe-runner --library steps/steps.py \
                       --diagram performant.svg performant.json
Justification: performant
  My model is performant

  ✔ Evidence    Model is available           # performant:e1
  ✔ Evidence    Test dataset is available    # performant:e2
  ✔ Strategy    Accuracy is greater than 85  # performant:s
  ✔ Conclusion  My model is performant       # performant:c

4 elements (4 passed)
diagram: performant.svg
verdict: pass
```

The `sleep` calls stand for the time real checks would take: the run lasts about 7 seconds. The two pieces of evidence do not depend on each other, so the runner can execute them at the same time with `--jobs`, and the run lasts about 5 seconds.

```
step_02 $ jpipe-runner --jobs auto --library steps/steps.py performant.json
```

Before executing anything, the runner checks the step library against the justification. Not using a value inside the strategy, for instance, results in a warning.

```python
@strategy("performant:s", consumes=["model", "dataset"])
def accuracy_is_greater_than_85(model: str, dataset: str) -> Outcome:
    """[strategy] Accuracy is greater than 85"""
    accuracy = evaluate(model, "tests.csv")  # <== We're not using the "dataset" variable
    if accuracy > THRESHOLD:
        return Pass()
    return Fail(f"{model} reaches an accuracy of {accuracy}, not more than {THRESHOLD}")
```

```
step_02 $ jpipe-runner --library steps/steps.py performant.json
...
V16W warning [performant:s]: steps.accuracy_is_greater_than_85 never reads 'dataset', which it consumes: the argument claims a dependency the step does not have
  fix: Read it in the step, or remove it from consumes and from the function's parameters.

4 elements (4 passed)
1 diagnostic (1 warning)
verdict: pass
```

A warning does not fail the run. With `--strict`, warnings count as errors, and nothing runs.

## Step 03: Looping in Continuous Integration

- Code folder: `step_03`
- Workflow: [`.github/workflows/step_03.yml`](.github/workflows/step_03.yml)

Objective: we want to check the claim each time a pull request is made.

We just have to create a GitHub Actions workflow that starts the runner, using the [jPipe CI action](https://github.com/jpipe-mcscert/jpipe-ci-actions), when a pull request targeting this folder is made. The runner uses the justification file as the representation for the claim (JSON), and the Python step library we implemented to support the claim execution.

```yaml
name: jPipe Runner Workflow -- Step 03

... trigger, permissions, concurrency, clone repo, ...

      - name: Run jPipe Runner
        uses: jpipe-mcscert/jpipe-ci-actions@3.0.0
        with:
          runner-version: 4.6.0
          working-directory: step_02
          justification: performant.json
          library: steps/steps.py
          jobs: auto
          embed-image: true
          image-branch: diagram-images
```

We can simulate a modification in the code and make a pull request.

```
step_03 $ git checkout -b step_03
step_03 $ touch modified_file.py
step_03 $ git add modified_file.py
step_03 $ git commit -m "modified file added"
step_03 $ git push
```

And create a pull request on GitHub. The runner is triggered as a regular validation.

<div align="center">

![](./step_03/pending.png)

</div>

When the validation is done, the action comments on the pull request with the verdict of the claim validation and its diagram. Later runs edit that comment rather than add a new one. The same report is the job's summary, and the JSON report, the text report and the diagram are uploaded as an artifact of the run.

<div align="center">

![](./step_03/completed.png)

</div>

To cleanup the branches (optional):
```
git checkout main
git push -d origin step_03
git branch -D step_03
```

## Continuous evolution: Fairness matters

- Code folder: `step_04`
- Workflow: [`.github/workflows/step_04.yml`](.github/workflows/step_04.yml)

Objective: After review of our system, NLP experts are concerned by the fairness of the emotion detection model. They propose to use a counterfactual approach to evaluate fairness as a blackbox, and identify issues, that are then fixed in the training part.

They provide a new claim on how the model is considered fair, in the `fair.jd` file:

```
justification fair {
	conclusion c is "My model is fair"
	strategy s   is "Flip-rate is below 10%"
	s supports c

	evidence e1  is "Model is available"
	e1 supports s
	evidence e2  is "Counterfactual dataset is available"
	e2 supports s
}
```

<div align="center">

![](./step_04/fair.svg)

</div>


We can now _assemble_ this new claim with the previous one, to claim that we can now deploy our model based on (1) performance and (2) fairness.

```
load "../step_02/performant.jd"
load "./fair.jd"

justification deployable is assemble(fair, performant) {
	conclusionLabel: "Model is deployable"
	strategyLabel: "All conditions are met"
}
```

To get a graphical representation of the final claim:
```
step_04 $ jpipe process -m deployable -i deployable.jd -f SVG \
                -o deployable.svg
```

<div align="center">

![](./step_04/deployable.svg)

</div>

The composition engine identified that two pieces of evidence were shared, and unified them.

The step library of this step, `steps/steps.py`, implements every justification of the step: `performant`, `fair`, and their assembly. Comments split it into sections: what the models share, what belongs to each model, and what the assembly adds. A justification uses the steps whose ids it has, and the runner leaves the others out, so the same file runs each model alone, as well as their assembly.

The unified evidence keeps the ids it had in both models, so one function implements it under both:

```python
@evidence("fair:e1", "performant:e1",
          observes={"model_file": JsonValue("mocks.json", "/model_file")},
          produces=["model"])
def model_is_available(model_file: str) -> Outcome:
    """[evidence] Model is available"""
    if model_file.startswith("https"):
        return Pass(model=model_file)
    return Fail(f"{model_file} is not a downloadable model")
```

The performance section is the library of step 2, without the evidence that is now shared. The fairness section implements the rest of the fairness evaluation.

```python
@evidence("fair:e2",
          observes={"counterfactual_file": JsonValue("mocks.json", "/counterfacts"),
                    "flip_rate": JsonValue("mocks.json", "/flip_rate")},
          produces=["counterfactual", "flip_rate"])
def counterfactual_dataset_is_available(counterfactual_file: str,
                                        flip_rate: float) -> Outcome:
    """[evidence] Counterfactual dataset is available"""
    if counterfactual_file.endswith(".csv"):
        return Pass(counterfactual=counterfactual_file, flip_rate=flip_rate)
    return Fail(f"{counterfactual_file} is not a CSV dataset")


@strategy("fair:s", consumes=["model", "counterfactual", "flip_rate"])
def flip_rate_is_below_10(model: str, counterfactual: str, flip_rate: float) -> Outcome:
    """[strategy] Flip-rate is below 10%"""
    if flip_rate < THRESHOLD:
        return Pass()
    return Fail(f"{model} flips {flip_rate:.0%} of the predictions on {counterfactual}, "
                f"not less than {THRESHOLD:.0%}")
```

The assembly also added a strategy, _All conditions are met_, that no model defined: it has a section of its own. The runner calls it only once both sub-conclusions hold, so its step has nothing more to check:

```python
@strategy("deployable:assembleStrategy")
def all_conditions_are_met() -> Outcome:
    """[strategy] All conditions are met"""
    return Pass()
```

For the sake of the demo, let's assume that the flip-rate is actually decent, but that accuracy of the model decreased to 0.82 with the new fairness remediation training (`step_04/steps/mocks.json`).

```json
{
    "model_file":   "https://huggingface.co/boltuix/bert-emotion",
    "test_dataset": "tests.csv",
    "accuracy":     0.82,
    "counterfacts": "counterfacts.csv",
    "flip_rate":    0.08
}
```

Each model can still be run alone, once compiled into JSON, on the same library. The model is fair:

```
step_04 $ jpipe process -m fair -i fair.jd -f JSON -o fair.json
step_04 $ jpipe-runner --library steps/steps.py fair.json
...
4 elements (4 passed)
verdict: pass
```

The performance justification (`performant.json`, compiled with `-m performant -i deployable.jd`) fails on its own. So does the assembled one: the runner identifies that the claim about deployability does not hold anymore, and why. Everything above the failing strategy is not run.

```
step_04 $ jpipe-runner --library steps/steps.py deployable.json
Justification: deployable
  Model is deployable

  ✔ Evidence        Model is available                   # deployable:unified_0
  ✔ Evidence        Counterfactual dataset is available  # deployable:fair:e2
  ✔ Strategy        Flip-rate is below 10%               # deployable:fair:s
  ✔ Sub-conclusion  My model is fair                     # deployable:fair:c
  ✔ Evidence        Test dataset is available            # deployable:performant:e2
  ✘ Strategy        Accuracy is greater than 85          # deployable:performant:s
      steps.accuracy_is_greater_than_85: https://huggingface.co/boltuix/bert-emotion reaches an accuracy of 0.82 on tests.csv, not more than 0.85
  - Sub-conclusion  My model is performant               # deployable:performant:c
      not run: deployable:performant:s did not pass
  - Strategy        All conditions are met               # deployable:assembleStrategy
      not run: deployable:performant:s did not pass
  - Conclusion      Model is deployable                  # deployable:assembleConclusion
      not run: deployable:performant:s did not pass

9 elements (1 failed, 3 skipped, 5 passed)
verdict: fail
```

We can adapt the workflow to use the new justification, and push the code.

```
step_04 $ git checkout -b step_04
step_04 $ touch modified_file.py
step_04 $ git add modified_file.py
step_04 $ git commit -m "Step 4 - modified file added"
step_04 $ git push
```

And we can create a pull request. The runner is triggered, and identifies that the claim about deployability is not true anymore. Depending on how the GitHub repository is configured, a failing workflow can be used to prevent merging this code into the main branch.


<div align="center">

![](./step_04/failure.png)

</div>

To cleanup the branches (optional):

```
git checkout main
git push -d origin step_04
git branch -D step_04
```

## Step 5: Fixing the accuracy issue.

- Code folder: `step_05`
- Workflow: [`.github/workflows/step_05.yml`](.github/workflows/step_05.yml)


Objective: The system can't be deployed anymore, this needs to be fixed.

One option is to play with the training until both fairness and performance are OK. NLP experts have few confidence on this approach. But they can identify a tradeoff: an accuracy of 0.80 would be ok, as long as the model converges while training.

The first step is to define how to claim that the training process converges. This can be reasonably done by keeping logs of intermediate versions of the model.

```
justification convergence {
	conclusion converged is "The trained model converges"
	strategy check_convergence is "Assessing logs to measure convergence"
	check_convergence supports converged

	evidence e1 is "Trained model is available"
	e1 supports check_convergence

	evidence e2 is "Intermediate logs are available"
	e2 supports check_convergence
}
```

To get the graphical representation:
```
step_05 $ jpipe process -m convergence -i final.jd -f SVG \
                -o convergence.svg
```

We can now refine the argument that _the model is available_, by using this new convergence claim to refine it.


```
justification deployable is assemble(fair, performant) {
	conclusionLabel: "Model is deployable"
	strategyLabel: "All conditions are met"
}

justification final is refine(deployable, convergence) {
	hook: "performant:e1"
}

```

To get the final claim:

```
step_05 $ jpipe process -m final -i final.jd -f SVG -o final.svg
```

<div align="center">

![](./step_05/final.svg)

</div>

The step library, `steps/steps.py`, is the one of step 4, with a lowered threshold for performance, and a new section for convergence. Each model still runs alone on it, the new one included:

```
step_05 $ jpipe process -m convergence -i final.jd -f JSON -o convergence.json
step_05 $ jpipe-runner --library steps/steps.py convergence.json
...
4 elements (4 passed)
verdict: pass
```

The evidence _Model is available_ is now a sub-conclusion, argued by the convergence justification: the model the strategies consume now comes from the evidence _Trained model is available_.

```python
@evidence("convergence:e1",
          observes={"model_file": JsonValue("mocks.json", "/model_file")},
          produces=["model"])
def trained_model_is_available(model_file: str) -> Outcome:
    """[evidence] Trained model is available"""
    if model_file.startswith("https"):
        return Pass(model=model_file)
    return Fail(f"{model_file} is not a downloadable model")
```

The step of _Model is available_ still binds the refined element, through the ids it keeps from `fair` and `performant`: it now runs after the convergence argument, as a cross-check of the same claim. Each strategy above it then has two supporters that produce a model, that cross-check and the evidence _Trained model is available_, and the runner does not guess which one it means. Each strategy names it, with `Produced`. In the fairness section, `fair:e1` is the evidence of `fair` when it runs alone, and the refined element in `final`:

```python
@strategy("fair:s",
          consumes={"model": Produced("model", by="fair:e1"),
                    "counterfactual": "counterfactual",
                    "flip_rate": "flip_rate"})
def flip_rate_is_below_10(model: str, counterfactual: str, flip_rate: float) -> Outcome:
```

The strategies above it only run once the model is known to converge, and the accuracy of 0.82 now clears the threshold of 0.80.

```
step_05 $ jpipe-runner --library steps/steps.py final.json
...
V06W warning [final:hook]: steps.model_is_available is declared as evidence, for 'fair:e1' in 'fair', which composition made the sub-conclusion 'final:hook': it runs as a cross-check of the argument below it
  fix: Nothing to do for a cross-check. If the library serves only the composed model, declare the step with @sub_conclusion.

12 elements (12 passed)
1 diagnostic (1 warning)
verdict: pass
```

The warning says that the step written for an evidence now checks a sub-conclusion. Here it is intended, since the same library also runs `fair` and `performant` alone, where that element is an evidence. With `--strict`, it would count as an error.

And, as usual, we can validate this claim through the CI/CD on GitHub, by creating a pull request.

```
step_05 $ git checkout -b step_05
step_05 $ touch modified_file.py
step_05 $ git add modified_file.py
step_05 $ git commit -m "Step 5 - modified file added"
step_05 $ git push
```

<div align="center">

![](./step_05/valid.png)

</div>

To cleanup the branches (optional):

```
git checkout main
git push -d origin step_05
git branch -D step_05
```
