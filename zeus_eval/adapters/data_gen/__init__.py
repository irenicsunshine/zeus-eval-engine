# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/adapters/data_gen/__init__.py
"""
# Data Generation

A task to generate synthetic data for Zeus Tasks. This generates the inputs, which then can be run through the task.

Optional human guidance can be provided to guide the generation process.
"""

from . import data_gen_task

__all__ = ["data_gen_task"]
