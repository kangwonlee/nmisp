import copy
import json
import pathlib
import sys
import warnings
from typing import Any, Dict, List

import nbformat
import pytest


utils_tests_path = pathlib.Path(__file__).parent.resolve()
utils_path = utils_tests_path.parent.resolve()

sys.path.insert(
    0,
    str(utils_path),
)


import find_in_notebook_files as fnf


CELL = Dict[str, Any]
NOTEBOOK = Dict[str, List[CELL]]


@pytest.fixture
def base_notebook_data() -> NOTEBOOK:
    """Fixture providing base notebook data as a dictionary."""
    return {
        "cells": [
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": "abc\ndef\n",
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": "a = 1\nb = 2\n",
            }
        ],
    }


@pytest.fixture
def notebook_file(
        base_notebook_data:NOTEBOOK,
        tmp_path:pathlib.Path) -> fnf.NotebookFile:
    """Fixture creating a temporary notebook file from base data."""
    ipynb_file = tmp_path / "test_notebook.ipynb"
    with ipynb_file.open("w", encoding="utf-8") as f:
        json.dump(base_notebook_data, f, indent=1, ensure_ascii=False)

    return fnf.NotebookFile(ipynb_file)


@pytest.fixture
def notebook_file_with_ids(
        base_notebook_data:NOTEBOOK,
        tmp_path:pathlib.Path) -> fnf.NotebookFile:  # Added type hint
    """Fixture creating a temporary notebook file with cell IDs."""
    ipynb_file = tmp_path / "test_notebook_with_ids.ipynb"

    nb_data_with_ids = copy.deepcopy(base_notebook_data)
    for i, cell in enumerate(nb_data_with_ids["cells"]):
        cell.update({"id": f"cell-{i}", "metadata": {"id": f"metadata-cell-{i}"}})

    with ipynb_file.open("w", encoding="utf-8") as f:
        nbformat.write(nb_data_with_ids, f)  # Use json.dump here

    return fnf.NotebookFile(ipynb_file)


def test_split_source_lines(
        notebook_file:fnf.NotebookFile):
    """Test splitting cell source code into individual lines."""
    nb = notebook_file
    original_sources = [cell.source for cell in nb.nb_node.cells]

    # function under test
    nb.split_source_lines()

    for i, cell in enumerate(nb.nb_node.cells):
        assert isinstance(cell.source, list)
        assert cell.source == original_sources[i].splitlines(keepends=True)


def test_write(
        notebook_file:fnf.NotebookFile, tmp_path):
    """Test writing the modified notebook to a new file."""
    nb = notebook_file
    nb.split_source_lines()

    new_ipynb_path = tmp_path / "new.ipynb"
    # function under test
    nb.write(new_ipynb_path)

    with new_ipynb_path.open("r", encoding="utf-8") as f:
        nb_new = nbformat.read(f, nbformat.NO_CONVERT)

    # Compare cell sources from the original and written notebooks
    for original_cell, new_cell in zip(notebook_file.nb_node.cells, nb_new.cells):
        assert original_cell.source == new_cell.source


def test_remove_cell_id_from_nodes(
        notebook_file_with_ids:fnf.NotebookFile):
    """Test removing cell IDs from the notebook."""
    nb = notebook_file_with_ids
    assert any("id" in cell or "id" in cell.get("metadata", {}) for cell in nb.nb_node.cells)

    # function under test
    modified = nb.remove_cell_id_from_nodes()
    assert modified  # Check if any IDs were removed
    assert not any("id" in cell or "id" in cell.get("metadata", {}) for cell in nb.nb_node.cells)


@pytest.mark.parametrize(
    "minor, b_has_id, expected_minor, expected_modified",
    [
        (5, True, 4, True),
        (5, False, 4, True),
        (4, False, 4, False),
        (2, False, 2, False),
    ],
)
def test_remove_cell_id_from_nodes__format_matches(
        base_notebook_data:NOTEBOOK, tmp_path:pathlib.Path,
        minor:int, b_has_id:bool, expected_minor:int, expected_modified:bool):
    """Without cell IDs, the notebook must not claim format 4.5, which needs them."""
    nb_data = {
        **copy.deepcopy(base_notebook_data),
        "metadata": {}, "nbformat": 4, "nbformat_minor": minor,
    }
    if b_has_id:
        for i, cell in enumerate(nb_data["cells"]):
            cell["id"] = f"cell-{i}"

    ipynb_file = tmp_path / "format.ipynb"
    ipynb_file.write_text(json.dumps(nb_data), encoding="utf-8")
    nb = fnf.NotebookFile(ipynb_file)

    # function under test
    assert nb.remove_cell_id_from_nodes() == expected_modified

    new_file = tmp_path / "new.ipynb"
    nb.write(new_file)
    written = json.loads(new_file.read_text(encoding="utf-8"))

    assert written["nbformat_minor"] == expected_minor
    assert not any("id" in cell for cell in written["cells"])

    # a missing ID is only a warning in nbformat today: make it an error here
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        nbformat.validate(written)


@pytest.fixture
def notebook_file_with_trailing_spaces(
        base_notebook_data:NOTEBOOK,
        tmp_path:pathlib.Path) -> fnf.NotebookFile:
    """Fixture creating a temporary notebook with trailing spaces in cells."""
    nb_data_with_spaces = copy.deepcopy(base_notebook_data)
    for cell in nb_data_with_spaces["cells"]:
        if "source" in cell:
            cell["source"] = cell["source"].replace("\n", "  \n")  # Add trailing spaces

    ipynb_file = tmp_path / "test_notebook_trailing_spaces.ipynb"
    with ipynb_file.open("w", encoding="utf-8") as f:
        json.dump(nb_data_with_spaces, f, indent=1, ensure_ascii=False)

    return fnf.NotebookFile(ipynb_file)


def test_remove_blank_spaces_from_a_cell(
        notebook_file_with_trailing_spaces:fnf.NotebookFile):
    """Test removing trailing spaces from a single cell."""
    nb = notebook_file_with_trailing_spaces
    cell = nb.gen_cells().__next__()  # Get the first cell

    assert cell["source"].endswith("  \n")  # Confirm trailing spaces
    modified = nb.remove_blank_spaces_from_a_cell(cell)
    assert modified
    assert not cell["source"].endswith("  \n")  # Confirm spaces removed


def test_remove_blank_spaces_from_nodes(
        notebook_file_with_trailing_spaces:fnf.NotebookFile):
    """Test removing trailing spaces from all cells in the notebook."""
    nb = notebook_file_with_trailing_spaces
    for cell in nb.gen_cells():
        assert cell["source"].endswith("  \n")  # Confirm trailing spaces

    modified = nb.remove_blank_spaces_from_nodes()
    assert modified

    for cell in nb.gen_cells():
        assert not cell["source"].endswith("  \n")  # Confirm spaces removed


def test_remove_blank_spaces_from_non_string_source(
        notebook_file_with_trailing_spaces:fnf.NotebookFile):
    """Test error handling when the cell source is not a string."""
    nb = notebook_file_with_trailing_spaces
    cell = {"source": 123}  # Non-string source
    with pytest.raises(TypeError):
        nb.remove_blank_spaces_from_a_cell(cell)


@pytest.fixture
def empty_cell() -> CELL:
    """Fixture providing an empty cell."""
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [],
    }


def test_remove_blank_spaces_from_empty_source(
        notebook_file_with_trailing_spaces:fnf.NotebookFile,
        empty_cell:CELL):
    """A cell with an empty source stays as it is."""
    nb = notebook_file_with_trailing_spaces

    input_cell = copy.deepcopy(empty_cell)
    # function under test
    result = nb.remove_blank_spaces_from_a_cell(input_cell)
    # no changes should be made to the cell
    assert not result
    assert input_cell == empty_cell


@pytest.fixture
def one_notebook_repo(tmp_path:pathlib.Path, monkeypatch) -> pathlib.Path:
    """A folder with one notebook, in place of the repository"""
    path = tmp_path / "chapter" / "sample.ipynb"
    path.parent.mkdir()
    nb = nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell("import math\n")])
    nbformat.write(nb, path)

    monkeypatch.setattr(fnf, "get_chapter_par_dir", lambda: str(tmp_path))

    return path


@pytest.mark.parametrize("switches", [
    ("False", "False", "False"),
    ("True", "True", "False"),
    ("False", "True", "True"),
])
def test_main__a_switch_is_off__file_stays_as_it_is(
        one_notebook_repo:pathlib.Path, switches):
    before = one_notebook_repo.read_bytes()

    fnf.main(["import", "IMPORT", *switches])

    assert one_notebook_repo.read_bytes() == before


def test_main__all_switches_on__file_changes(one_notebook_repo:pathlib.Path):
    fnf.main(["import", "IMPORT", "True", "True", "True"])

    assert "IMPORT math" in one_notebook_repo.read_text(encoding="utf-8")


def test_get_param__neither_true_nor_false__error():
    with pytest.raises(ValueError, match="expected True or False"):
        fnf.get_param(["import", "IMPORT", "True", "True", "no"])


def write_config(path:pathlib.Path, replace_this:str, to_this:str, arm:str="False") -> str:
    path.write_text(
        "[control]\n"
        "verbose = True\n"
        "replace = True\n"
        f"arm = {arm}\n"
        "\n"
        "[string]\n"
        f"replace this = {replace_this}\n"
        f"to this = {to_this}\n",
        encoding="utf-8",
    )
    return str(path)


def test_get_param__config_file__sample_in_docstring(tmp_path):
    config = write_config(tmp_path / "finf.cfg", r"r'#+\s+(하중)$'", "'''하중<br>Load'''")

    assert (r"#+\s+(하중)$", "하중<br>Load", True, True, False) == fnf.get_param([], config)


def test_get_param__config_file__percent_sign(tmp_path):
    config = write_config(tmp_path / "finf.cfg", "'%s'", "'%d'")

    assert ("%s", "%d") == fnf.get_param([], config)[:2]


@pytest.mark.parametrize("text, expected", [("True", True), ("true", True), ("False", False)])
def test_get_param__config_file__switch(tmp_path, text, expected):
    config = write_config(tmp_path / "finf.cfg", "'a'", "'b'", arm=text)

    assert expected == fnf.get_param([], config)[-1]


def test_get_param__config_file__neither_true_nor_false__error(tmp_path):
    config = write_config(tmp_path / "finf.cfg", "'a'", "'b'", arm="yes")

    with pytest.raises(ValueError, match="expected True or False"):
        fnf.get_param([], config)


if "__main__" == __name__:
    pytest.main([__file__])
