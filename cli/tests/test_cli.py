import pytest
from typer.testing import CliRunner

from cozitopia_cli.cli import app
from cozitopia_cli.repo import DocsRepo


@pytest.fixture
def runner(docs_repo: DocsRepo, monkeypatch: pytest.MonkeyPatch) -> CliRunner:
    monkeypatch.chdir(docs_repo.root)
    monkeypatch.setattr("cozitopia_cli.cli.git_author", lambda: "Verena")
    return CliRunner()


def test_docs_new_then_check(runner: CliRunner, docs_repo: DocsRepo) -> None:
    created = runner.invoke(app, ["docs", "new", "Fenster putzen", "--lang", "en"])

    checked = runner.invoke(app, ["docs", "check"])

    assert created.exit_code == 0
    assert "docs/fenster-putzen.md" in created.output
    assert (docs_repo.docs_dir / "fenster-putzen.md").is_file()
    assert checked.exit_code == 0
    assert "2 Docs ok" in checked.output


def test_docs_check_fails_on_problems(runner: CliRunner, docs_repo: DocsRepo) -> None:
    (docs_repo.assets_dir / "plan.svg").write_text("<svg/>")

    result = runner.invoke(app, ["docs", "check"])

    assert result.exit_code == 1
