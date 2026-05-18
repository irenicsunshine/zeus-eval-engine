# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/datamodel/feedback.py
from pydantic import Field

from zeus_eval.datamodel.basemodel import ZeusParentedModel
from zeus_eval.datamodel.datamodel_enums import FeedbackSource


class Feedback(ZeusParentedModel):
    """Feedback on a task run.

    Supports multi-source feedback: different users, automated systems, and
    different locations in the UI can each contribute independent feedback
    entries on the same task run.
    """

    feedback: str = Field(
        min_length=1,
        description="Free-form text feedback on the task run.",
    )
    source: FeedbackSource = Field(
        description="Where this feedback originated, e.g. 'run-page' or 'spec-feedback'.",
    )
