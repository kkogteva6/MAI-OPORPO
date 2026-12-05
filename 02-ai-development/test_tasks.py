import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from click.testing import CliRunner

from tasks import cli


class TaskCliTests(unittest.TestCase):
    def setUp(self):
        temporary_directory = TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(temporary_directory.cleanup)
        self.path = Path(temporary_directory.name) / "tasks.json"
        self.runner = CliRunner()

    def run_cli(self, *args, exit_code=0):
        result = self.runner.invoke(cli, ["--file", str(self.path), *args])
        self.assertEqual(result.exit_code, exit_code, (result.output, result.exception))
        return result.output

    def test_list_when_empty(self):
        self.assertIn("Список задач пуст", self.run_cli("list"))

    def test_add_and_list(self):
        self.assertIn("№1", self.run_cli("add", "Отчёт [SCA]", "--due", "2026-12-10"))
        output = self.run_cli("list")
        self.assertIn("Отчёт [SCA]", output)
        self.assertIn("2026-12-10", output)
        self.assertIn("Открыта", output)

    def test_mark_done(self):
        self.run_cli("add", "Проверить SBOM")
        self.run_cli("done", "1")
        self.assertIn("Выполнена", self.run_cli("list"))

    def test_delete_keeps_other_tasks_and_does_not_reuse_id(self):
        self.run_cli("add", "Первая")
        self.run_cli("add", "Вторая")
        self.run_cli("delete", "2")
        output = self.run_cli("list")
        self.assertIn("Первая", output)
        self.assertNotIn("Вторая", output)
        self.assertIn("№3", self.run_cli("add", "Третья"))

    def test_rejects_invalid_title_and_due_date(self):
        self.run_cli("add", "  ", exit_code=2)
        self.run_cli("add", "Отчёт", "--due", "2026-02-30", exit_code=2)
        self.run_cli("add", "Отчёт", "--due", "2026-12", exit_code=2)
        self.assertFalse(self.path.exists())

    def test_reports_unknown_id(self):
        for command in ("done", "delete"):
            with self.subTest(command=command):
                self.assertIn("№99 не найдена", self.run_cli(command, "99", exit_code=1))


if __name__ == "__main__":
    unittest.main()
