# Step library for jpipe-runner 4, started from the skeleton the compiler generates:
#   jpipe process -m deployable -i deployable.jd -f PYTHON
# https://github.com/jpipe-mcscert/jpipe-runner/blob/main/docs/authoring.md
#
# One library implements every justification of this step: the runner leaves out the
# steps whose ids a justification does not have. Each model runs alone, and so does
# their assembly:
#   jpipe-runner --library steps/steps.py performant.json
#   jpipe-runner --library steps/steps.py fair.json
#   jpipe-runner --library steps/steps.py --diagram deployable.svg deployable.json
#
# For the sake of the demo, everything is mocked: the evidence reads its facts from
# mocks.json, and so does the evaluation of the model on the test dataset. The fairness
# remediation lowered the model's accuracy to 0.82, so `performant` and `deployable` fail.

import json
from pathlib import Path

from jpipe_runner import Fail, JsonValue, Outcome, Pass, evidence, strategy

MOCKS = Path(__file__).parent / "mocks.json"
ACCURACY_THRESHOLD = 0.85
FLIP_RATE_THRESHOLD = 0.10

################
#### Shared ####
################


# Both models need the model: the assembly unified their two pieces of evidence into one,
# which keeps both ids as aliases. One function implements it under both, for each model
# alone and for their assembly.
@evidence("fair:e1", "performant:e1",
          observes={"model_file": JsonValue("mocks.json", "/model_file")},
          produces=["model"])
def model_is_available(model_file: str) -> Outcome:
    """[evidence] Model is available"""
    if model_file.startswith("https"):
        return Pass(model=model_file)
    return Fail(f"{model_file} is not a downloadable model")


#################################
#### Performance: performant ####
#################################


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


@strategy("performant:s", consumes=["model", "dataset"])
def accuracy_is_greater_than_85(model: str, dataset: str) -> Outcome:
    """[strategy] Accuracy is greater than 85"""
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


@strategy("fair:s", consumes=["model", "counterfactual", "flip_rate"])
def flip_rate_is_below_10(model: str, counterfactual: str, flip_rate: float) -> Outcome:
    """[strategy] Flip-rate is below 10%"""
    if flip_rate < FLIP_RATE_THRESHOLD:
        return Pass()
    return Fail(f"{model} flips {flip_rate:.0%} of the predictions on {counterfactual}, "
                f"not less than {FLIP_RATE_THRESHOLD:.0%}")


##############################
#### Assembly: deployable ####
##############################


# No source model has the strategy `assemble` adds. It runs only once both
# sub-conclusions hold, so it has nothing more to check.
@strategy("deployable:assembleStrategy")
def all_conditions_are_met() -> Outcome:
    """[strategy] All conditions are met"""
    return Pass()
