# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/datamodel/data_guide.py
from pydantic import Field

from zeus_eval.datamodel.basemodel import ZeusParentedModel


class DataGuide(ZeusParentedModel):
    """Persistent data guide for synthetic data generation, stored as a child
    of a Task.

    The guide is a single markdown body — typically two top-level sections:
    `# Reference Examples` (user-authored input/output pairs) and
    `# Guidelines & Rules` (structural and semantic constraints, often
    LLM-authored via refine). Either or both may be present; the metaprompter
    treats the whole body as one editable artifact and returns a refined
    version on each refine pass.
    """

    guide: str = Field(
        default="",
        description="Markdown body of the data guide. Typically contains a `# Reference Examples` section and a `# Guidelines & Rules` section.",
    )
