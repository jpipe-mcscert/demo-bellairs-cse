# Step library for jpipe-runner 4, started from the skeleton the compiler generates:
#   jpipe process -m final -i final.jd -f PYTHON
# https://github.com/jpipe-mcscert/jpipe-runner/blob/main/docs/authoring.md
#
# One library implements every justification of this step: the runner leaves out the
# steps whose ids a justification does not have. Each model runs alone, and so do their
# compositions:
#   jpipe-runner --library steps/steps.py convergence.json
#   jpipe-runner --library steps/steps.py performant.json
#   jpipe-runner --library steps/steps.py fair.json
#   jpipe-runner --library steps/steps.py deployable.json
#   jpipe-runner --library steps/steps.py --diagram final.svg final.json
#
# For the sake of the demo, everything is mocked: the evidence reads its facts from
# mocks.json, and so does the evaluation of the model on the test dataset. The accuracy
# is still 0.82, which now clears the lowered threshold of 0.80, as long as the training
# converges.

import json
from pathlib import Path

from jpipe_runner import Fail, JsonValue, Outcome, Pass, Produced, evidence, strategy

MOCKS = Path(__file__).parent / "mocks.json"
ACCURACY_THRESHOLD = 0.80
FLIP_RATE_THRESHOLD = 0.10

################
#### Shared ####
################


# Both models need the model: the assembly unified their two pieces of evidence into one,
# which keeps both ids as aliases. One function implements it under both.
#
# In `final`, the refinement argues this claim with the convergence justification: the
# element is now a sub-conclusion, and this step still binds it, through its aliases. It
# runs after the convergence argument, as a cross-check of the same claim, which the
# runner reports as a warning (V06W).
@evidence("fair:e1", "performant:e1",
          observes={"model_file": JsonValue("mocks.json", "/model_file")},
          produces=["model"])
def model_is_available(model_file: str) -> Outcome:
    """[evidence] Model is available"""
    if model_file.startswith("https"):
        return Pass(model=model_file)
    return Fail(f"{model_file} is not a downloadable model")


######################################
#### Performance: performant (80) ####
######################################


@evidence("performant:e2",
          observes={"dataset_file": JsonValue("mocks.json", "/test_dataset")},
          produces=["dataset"])
def test_dataset_is_available(dataset_file: str) -> Outcome:
    """[evidence] Test dataset is available"""
    if dataset_file.endswith(".csv"):
        return Pass(dataset=dataset_file)
    return Fail(f"{dataset_file} is not a CSV dataset")


def evaluate(model: str, dataset: str) -> float:
    """The accuracy of the model on the dataset.

    It should run the model on each sample of the dataset. For the sake of the demo, it
    reads the accuracy from mocks.json instead.
    """
    mocks = json.loads(MOCKS.read_text(encoding="utf-8"))
    return mocks["accuracy"]


# In `final`, two supporters produce a model: the cross-check above, and the evidence of
# the convergence argument below it. `Produced` names the one this strategy means: the
# step of "Model is available", which is the evidence `performant:e1` when `performant`
# runs alone.
@strategy("performant:s",
          consumes={"model": Produced("model", by="performant:e1"),
                    "dataset": "dataset"})
def accuracy_is_greater_than_80(model: str, dataset: str) -> Outcome:
    """[strategy] Accuracy is greater than 80"""
    accuracy = evaluate(model, dataset)
    if accuracy > ACCURACY_THRESHOLD:
        return Pass()
    return Fail(f"{model} reaches an accuracy of {accuracy} on {dataset}, "
                f"not more than {ACCURACY_THRESHOLD}")


########################
#### Fairness: fair ####
########################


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


# As for performance, `Produced` names the model this strategy means.
@strategy("fair:s",
          consumes={"model": Produced("model", by="fair:e1"),
                    "counterfactual": "counterfactual",
                    "flip_rate": "flip_rate"})
def flip_rate_is_below_10(model: str, counterfactual: str, flip_rate: float) -> Outcome:
    """[strategy] Flip-rate is below 10%"""
    if flip_rate < FLIP_RATE_THRESHOLD:
        return Pass()
    return Fail(f"{model} flips {flip_rate:.0%} of the predictions on {counterfactual}, "
                f"not less than {FLIP_RATE_THRESHOLD:.0%}")


##################################
#### Convergence: convergence ####
##################################


@evidence("convergence:e1",
          observes={"model_file": JsonValue("mocks.json", "/model_file")},
          produces=["model"])
def trained_model_is_available(model_file: str) -> Outcome:
    """[evidence] Trained model is available"""
    if model_file.startswith("https"):
        return Pass(model=model_file)
    return Fail(f"{model_file} is not a downloadable model")


@evidence("convergence:e2",
          observes={"log_file": JsonValue("mocks.json", "/log_file")},
          produces=["logs"])
def intermediate_logs_are_available(log_file: str) -> Outcome:
    """[evidence] Intermediate logs are available"""
    if log_file.endswith(".json"):
        return Pass(logs=log_file)
    return Fail(f"{log_file} is not a JSON training log")


@strategy("convergence:check_convergence", consumes=["model", "logs"])
def assessing_logs_to_measure_convergence(model: str, logs: str) -> Outcome:
    """[strategy] Assessing logs to measure convergence"""
    # We're pretending to read the losses of the intermediate versions of the model
    if model and logs:
        return Pass()
    return Fail(f"{logs} does not show that {model} converges")


##############################
#### Assembly: deployable ####
##############################


# No source model has the strategy `assemble` adds. It runs only once both
# sub-conclusions hold, so it has nothing more to check.
@strategy("deployable:assembleStrategy")
def all_conditions_are_met() -> Outcome:
    """[strategy] All conditions are met"""
    return Pass()
