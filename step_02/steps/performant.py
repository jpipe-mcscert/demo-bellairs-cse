# Step library for jpipe-runner 4, started from the skeleton the compiler generates:
#   jpipe process -m performant -i performant.jd -f PYTHON
# https://github.com/jpipe-mcscert/jpipe-runner/blob/main/docs/authoring.md
#
#   jpipe-runner --library steps/performant.py --diagram performant.svg performant.json
#
# For the sake of the demo, everything is mocked: the evidence reads its facts from
# mocks.json, and the sleeps stand for the time real checks would take. The two pieces of
# evidence are independent: `--jobs 2` runs them at the same time.

import time

from jpipe_runner import Fail, JsonValue, Outcome, Pass, evidence, strategy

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
          observes={"dataset_file": JsonValue("mocks.json", "/test_dataset"),
                    "accuracy": JsonValue("mocks.json", "/accuracy")},
          produces=["dataset", "accuracy"])
def test_dataset_is_available(dataset_file: str, accuracy: float) -> Outcome:
    """[evidence] Test dataset is available"""
    time.sleep(3)  # We're pretending to load the dataset, and the model's results on it
    if dataset_file.endswith(".csv"):
        return Pass(dataset=dataset_file, accuracy=accuracy)
    return Fail(f"{dataset_file} is not a CSV dataset")


@strategy("performant:s", consumes=["model", "dataset", "accuracy"])
def accuracy_is_greater_than_85(model: str, dataset: str, accuracy: float) -> Outcome:
    """[strategy] Accuracy is greater than 85"""
    time.sleep(2)  # We're pretending to evaluate the model on the dataset
    if accuracy > THRESHOLD:
        return Pass()
    return Fail(f"{model} reaches an accuracy of {accuracy} on {dataset}, "
                f"not more than {THRESHOLD}")
