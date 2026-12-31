import pathlib

import nbformat
import pytest

import nb_file_util as nbutils


CODE = "# added by the test"


def write_notebook(path:pathlib.Path) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    nb_node = nbformat.v4.new_notebook(
        cells=[nbformat.v4.new_code_cell(source="a = 1")]
    )
    nbformat.write(nb_node, path)
    return path


def get_sources(path:pathlib.Path) -> list:
    return [cell["source"] for cell in nbutils.read_nodes_from_ipynb(path)["cells"]]


@pytest.fixture
def chapters(tmp_path:pathlib.Path) -> dict:
    """
    A small folder tree : some notebooks are one level down, others are not
    """
    found = [
        write_notebook(tmp_path / "00_intro" / "first.ipynb"),
        write_notebook(tmp_path / "00_intro" / "second.IPYNB"),
        write_notebook(tmp_path / "10_root_finding" / "third.ipynb"),
    ]
    skipped = [
        write_notebook(tmp_path / "top.ipynb"),
        write_notebook(tmp_path / ".hidden" / "hidden.ipynb"),
        write_notebook(tmp_path / "00_intro" / ".ipynb_checkpoints" / "first-checkpoint.ipynb"),
    ]
    (tmp_path / "00_intro" / "helper.py").write_text("a = 1\n", encoding="utf-8")

    return {"root": tmp_path, "found": found, "skipped": skipped}


def test_one_level_ipynb__finds_notebooks_one_level_down(chapters):
    result = list(nbutils.one_level_ipynb(chapters["root"]))

    assert sorted(result) == sorted(chapters["found"])


def test_one_level_ipynb__finds_notebooks_of_this_repository():
    assert list(nbutils.one_level_ipynb())


@pytest.mark.parametrize("b_debug", (True, False))
def test_add_code_to_all_ipynb_tree(chapters, b_debug):
    # the second run must not insert the same code again
    for _ in range(2):
        nbutils.add_code_to_all_ipynb_tree(0, CODE, chapters["root"], b_debug=b_debug)

    for path in chapters["found"]:
        assert get_sources(path) == [CODE, "a = 1"], path

    for path in chapters["skipped"]:
        assert get_sources(path) == ["a = 1"], path


@pytest.mark.parametrize("minor", (4, 5))
def test_insert_code_cell__valid_in_both_formats(minor):
    nb_node = nbformat.v4.new_notebook(nbformat_minor=minor)

    nbutils.insert_code_cell(nb_node, 0, CODE)

    # format 4.5 requires a cell id ; older formats do not allow one
    assert ("id" in nb_node["cells"][0]) == (5 <= minor)
    nbformat.validate(nb_node)
