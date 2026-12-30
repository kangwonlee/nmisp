"""
Copy .py files from nmisp into a checked-out nmisp_py directory.

CI handles checkout and commit/push via actions/checkout + git-auto-commit-action.
This script only does the file synchronisation.

Usage:
    python update_nmisp_py.py <nmisp_py_path>
"""

import os
import pathlib
import shutil
import sys

from typing import List


def main():
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <nmisp_py_path>")
        sys.exit(1)

    clone_dest = pathlib.Path(sys.argv[1]).resolve()
    assert clone_dest.exists(), f"nmisp_py path does not exist: {clone_dest}"

    sync(get_repo_path(), clone_dest)


def sync(repo_path:pathlib.Path, clone_dest:pathlib.Path):
    """
    Replace the .py files in clone_dest with the lesson helpers of repo_path
    """
    # Before removing anything, because this may raise an error
    helpers = get_lesson_helpers(repo_path)

    # Recursively remove all .py files in the nmisp_py repository
    for path in clone_dest.rglob("*.py"):
        os.remove(path)

    for path in helpers:
        print(path.relative_to(repo_path))
        shutil.copy(path, clone_dest / path.name)


def get_lesson_helpers(repo_path:pathlib.Path) -> List[pathlib.Path]:
    """
    .py files in the lesson folders such as 10_root_finding

    Other folders do not count : CI and users may keep a virtual environment
    or the nmisp_py clone inside the repository
    """
    helpers = {}

    for path in sorted(repo_path.glob("[0-9]*/**/*.py")):
        if "tests" == path.relative_to(repo_path).parts[1]:
            continue
        # nmisp_py has no folders, so a second file would replace the first one
        if path.name in helpers:
            raise ValueError(f"same file name twice: {helpers[path.name]} and {path}")
        helpers[path.name] = path

    return list(helpers.values())


def get_repo_path() -> pathlib.Path:
    """
    Get the path to the repository
    """
    util_path = pathlib.Path(__file__).parent.absolute()
    assert util_path.exists(), util_path
    assert util_path.is_dir()

    repo_path = util_path.parent.absolute()
    assert repo_path.exists(), repo_path
    assert repo_path.is_dir()
    return repo_path


if "__main__" == __name__:
    main()
