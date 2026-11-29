# Step library for jpipe-runner 4, started from the skeleton the compiler generates:
#   jpipe process -m performant -i performant.jd -f PYTHON
# https://github.com/jpipe-mcscert/jpipe-runner/blob/main/docs/authoring.md
#
#   jpipe-runner --library steps/performant.py --diagram performant.svg performant.json
#
# For the sake of the demo, everything is mocked: the evidence reads its facts from
# mocks.json, and so does the evaluation of the model on the test dataset. The sleeps
# stand for the time real checks would take. The two pieces of evidence are independent:
# `--jobs auto` runs them at the same time.

import json
import time
from pathlib import Path

from jpipe_runner import Fail, JsonValue, Outcome, Pass, evidence, strategy

MOCKS = Path(__file__).parent / "mocks.json"
THRESHOLD = 0.85

###          ###
## performant ##
###          ###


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
