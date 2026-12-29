import json
import pathlib

import pytest


ROOT = pathlib.Path(__file__).parent.parent.parent.absolute()

# sample notebooks for the tests keep their outputs on purpose
SKIP = {"tests", "utils", "__pycache__"}


def is_lesson(path:pathlib.Path) -> bool:
    folders = path.relative_to(ROOT).parts[:-1]
    return not any((name in SKIP) or name.startswith(".") for name in folders)


LESSONS = sorted(filter(is_lesson, ROOT.glob("**/*.ipynb")))


def get_cells_with_output(path:pathlib.Path) -> list:
    nb_node = json.loads(path.read_text(encoding="utf-8"))
    return [i for i, cell in enumerate(nb_node["cells"]) if cell.get("outputs")]


def test_lessons_found():
    assert LESSONS


def test_finds_saved_outputs():
    sample = pathlib.Path(__file__).parent / "sample_with_output.ipynb"
    assert get_cells_with_output(sample)


@pytest.mark.parametrize("path", LESSONS, ids=lambda path: path.relative_to(ROOT).as_posix())
def test_no_saved_outputs(path:pathlib.Path):
    cells = get_cells_with_output(path)

    assert not cells, (
        f"cells {cells} have saved outputs. To clear them:\n"
        f"python utils/ipynb_remove_output.py {path.relative_to(ROOT).as_posix()}"
    )
