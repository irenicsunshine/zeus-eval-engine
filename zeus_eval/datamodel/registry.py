# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/datamodel/registry.py
from zeus_eval.datamodel import Project
from zeus_eval.utils.config import Config


def all_projects() -> list[Project]:
    project_paths = Config.shared().projects
    if project_paths is None:
        return []
    projects = []
    for project_path in project_paths:
        try:
            projects.append(Project.load_from_file(project_path))
        except Exception:
            # deleted files are possible continue with the rest
            continue
    return projects
