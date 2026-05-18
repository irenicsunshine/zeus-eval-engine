# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/cli/cli.py
import typer

from zeus_eval.cli.commands import package_project, projects, tasks

app = typer.Typer(
    help="Zeus AI CLI - Build AI systems with evals, data gen, fine-tuning, and more.",
    no_args_is_help=True,
)

app.add_typer(projects.app, name="projects")
app.add_typer(tasks.app, name="tasks")
app.command(name="package_project")(package_project.package_project)
