# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/adapters/repair/__init__.py
"""
# Repair

A task to repair a task output. Used to fix up task outputs that don't meet the requirements.

Not intended to be persisted into a project file.
"""

from . import repair_task

__all__ = ["repair_task"]
