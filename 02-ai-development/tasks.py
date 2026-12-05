import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

import click
from dateutil.parser import isoparse
from rich.console import Console
from rich.table import Table
from rich.text import Text


def load_tasks(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"next_id": 1, "tasks": []}
    except (OSError, ValueError) as error:
        raise click.ClickException(f"Не удалось прочитать {path}: {error}") from error


def save_tasks(path, data):
    # Сначала записываем JSON целиком, затем заменяем файл задач.
    temporary_path = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as file:
            temporary_path = Path(file.name)
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temporary_path.replace(path)
    except OSError as error:
        raise click.ClickException(f"Не удалось сохранить {path}: {error}") from error
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def find_task(data, task_id):
    for task in data["tasks"]:
        if task["id"] == task_id:
            return task
    raise click.ClickException(f"Задача №{task_id} не найдена.")


@click.group()
@click.option(
    "--file", "path", type=click.Path(path_type=Path, dir_okay=False),
    default="tasks.json", show_default=True, help="Путь к файлу задач.",
)
@click.pass_context
def cli(context, path):
    """Ведёт список задач в локальном JSON-файле."""
    context.obj = path


@cli.command()
@click.argument("title")
@click.option("--due", help="Срок в формате ГГГГ-ММ-ДД.")
@click.pass_obj
def add(path, title, due):
    """Добавить задачу."""
    title = title.strip()
    if not title:
        raise click.BadParameter("Введите название задачи.", param_hint="TITLE")
    if due is not None:
        try:
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", due):
                raise ValueError
            due = isoparse(due).date().isoformat()
        except ValueError as error:
            raise click.BadParameter(
                "Укажите существующую дату в формате ГГГГ-ММ-ДД.",
                param_hint="--due",
            ) from error

    data = load_tasks(path)
    task_id = data["next_id"]
    data["tasks"].append({"id": task_id, "title": title, "due": due, "done": False})
    data["next_id"] += 1
    save_tasks(path, data)
    click.echo(f"Добавлена задача №{task_id}.")


@cli.command(name="list")
@click.pass_obj
def list_tasks(path):
    """Показать список задач."""
    tasks = load_tasks(path)["tasks"]
    if not tasks:
        click.echo("Список задач пуст.")
        return

    table = Table("ID", "Задача", "Срок", "Статус")
    for task in tasks:
        table.add_row(
            str(task["id"]),
            Text(task["title"]),
            task["due"] or "—",
            "Выполнена" if task["done"] else "Открыта",
        )
    Console().print(table)


@cli.command()
@click.argument("task_id", type=click.IntRange(min=1))
@click.pass_obj
def done(path, task_id):
    """Отметить задачу выполненной по ID."""
    data = load_tasks(path)
    find_task(data, task_id)["done"] = True
    save_tasks(path, data)
    click.echo(f"Задача №{task_id} выполнена.")


@cli.command()
@click.argument("task_id", type=click.IntRange(min=1))
@click.pass_obj
def delete(path, task_id):
    """Удалить задачу по ID."""
    data = load_tasks(path)
    data["tasks"].remove(find_task(data, task_id))
    save_tasks(path, data)
    click.echo(f"Задача №{task_id} удалена.")


if __name__ == "__main__":
    cli()
