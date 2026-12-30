import pathlib
import sys

import pytest

utils_tests_folder_path = pathlib.Path(__file__).parent.absolute()
assert utils_tests_folder_path.exists(), utils_tests_folder_path
assert utils_tests_folder_path.is_dir()

utils_folder_path = utils_tests_folder_path.parent
assert utils_folder_path.is_dir()
assert (utils_folder_path / "update_nmisp_py.py").exists(), utils_folder_path

sys.path.insert(
    0,
    str(utils_folder_path),
)

import update_nmisp_py as unp


def test_get_repo_path():
    repo_path = unp.get_repo_path()
    assert repo_path.exists()
    assert repo_path.is_dir()
    assert (repo_path / "utils" / "update_nmisp_py.py").exists()


def write(path:pathlib.Path, text:str="") -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def repo(tmp_path:pathlib.Path) -> pathlib.Path:
    """A small repository with two lesson helpers and files to leave out"""
    root = tmp_path / "nmisp"
    write(root / "10_root_finding" / "root_finding.py", "new")
    write(root / "50_ode" / "ode_solver.py", "ode")
    write(root / "50_ode" / "tests" / "test_ode_solver.py")
    write(root / "tests" / "test_nb.py")
    write(root / "utils" / "update_nmisp_py.py")
    write(root / "tutorial" / "build_util" / "build.py")
    write(root / "my_env" / "lib" / "package" / "module.py")
    return root


@pytest.fixture
def dest(repo:pathlib.Path) -> pathlib.Path:
    """The nmisp_py clone, inside the repository as in CI"""
    root = repo / "nmisp_py_dest"
    write(root / "README.md", "readme")
    write(root / "root_finding.py", "old")
    write(root / "removed_from_nmisp.py")
    return root


def get_files(root:pathlib.Path) -> dict:
    return {path.name: path.read_text(encoding="utf-8") for path in root.iterdir()}


def test_main__copies_only_lesson_helpers(repo, dest, monkeypatch):
    monkeypatch.setattr(unp, "get_repo_path", lambda: repo)
    monkeypatch.setattr(sys, "argv", ["update_nmisp_py.py", str(dest)])

    unp.main()

    assert get_files(dest) == {
        "README.md": "readme", "root_finding.py": "new", "ode_solver.py": "ode",
    }


def test_sync__same_name_twice__changes_nothing(repo, dest):
    write(repo / "50_ode" / "root_finding.py", "another")
    before = get_files(dest)

    with pytest.raises(ValueError, match="same file name twice"):
        unp.sync(repo, dest)

    assert get_files(dest) == before


def test_get_lesson_helpers__this_repository():
    names = {path.name for path in unp.get_lesson_helpers(unp.get_repo_path())}

    assert "root_finding.py" in names
    assert "test_nb.py" not in names
