# Step library for jpipe-runner 4, started from the skeleton the compiler generates:
#   jpipe process -m deployable -i deployable.jd -f PYTHON
# https://github.com/jpipe-mcscert/jpipe-runner/blob/main/docs/authoring.md
#
#   jpipe-runner --library steps/deployable.py --diagram deployable.svg deployable.json
#
# For the sake of the demo, everything is mocked: the evidence reads its facts from
# mocks.json. The fairness remediation lowered the model's accuracy to 0.82, so this
# justification fails.

from jpipe_runner import Fail, JsonValue, Outcome, Pass, evidence, strategy

ACCURACY_THRESHOLD = 0.85
FLIP_RATE_THRESHOLD = 0.10

################
#### Shared ####
################


# Both models need the model: the composition unified their two pieces of evidence into
# one, which keeps both ids as aliases.
@evidence("fair:e1", "performant:e1",
          observes={"model_file": JsonValue("mocks.json", "/model_file")},
          produces=["model"])
def model_is_available(model_file: str) -> Outcome:
    """[evidence] Model is available"""
    if model_file.startswith("https"):
        return Pass(model=model_file)
    return Fail(f"{model_file} is not a downloadable model")


# The strategy `assemble` adds runs only once both sub-conclusions hold.
@strategy("deployable:assembleStrategy")
def all_conditions_are_met() -> Outcome:
    """[strategy] All conditions are met"""
    return Pass()


#####################
#### Performance ####
#####################


@evidence("performant:e2",
          observes={"dataset_file": JsonValue("mocks.json", "/test_dataset"),
                    "accuracy": JsonValue("mocks.json", "/accuracy")},
          produces=["dataset", "accuracy"])
def test_dataset_is_available(dataset_file: str, accuracy: float) -> Outcome:
    """[evidence] Test dataset is available"""
    if dataset_file.endswith(".csv"):
        return Pass(dataset=dataset_file, accuracy=accuracy)
    return Fail(f"{dataset_file} is not a CSV dataset")


@strategy("performant:s", consumes=["model", "dataset", "accuracy"])
def accuracy_is_greater_than_85(model: str, dataset: str, accuracy: float) -> Outcome:
    """[strategy] Accuracy is greater than 85"""
    if accuracy > ACCURACY_THRESHOLD:
        return Pass()
    return Fail(f"{model} reaches an accuracy of {accuracy} on {dataset}, "
                f"not more than {ACCURACY_THRESHOLD}")


##################
#### Fairness ####
##################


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
