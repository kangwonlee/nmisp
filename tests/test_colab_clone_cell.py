"""
A notebook importing an nmisp_py helper (matshow, ode_solver, ...) needs the
Google Colab clone cell first.

On Colab, only the notebook itself is opened. The helper .py files arrive when
the clone cell runs `git clone .../nmisp_py`. The other CI jobs run notebooks
next to the helper files, so they pass even when that cell is missing (#442).
"""
import json
import pathlib
import re

from typing import Dict, FrozenSet, List

import pytest


REPO = pathlib.Path(__file__).resolve().parent.parent
# Lesson folders only: CI may keep a virtual environment inside the repo
LESSON = '[0-9][0-9]_*'

# utils/update_nmisp_py.py copies these files to the nmisp_py repository
HELPERS = frozenset(path.stem for path in REPO.glob(f'{LESSON}/*.py'))
NOTEBOOKS = sorted(
    path for path in REPO.glob(f'{LESSON}/**/*.ipynb')
    if '.ipynb_checkpoints' not in path.parts
)

IMPORT = re.compile(r'^[ \t]*(?:from[ \t]+(\w+)|import[ \t]+([^#\n]+))', re.MULTILINE)


def get_imported_modules(source:str) -> List[str]:
    """Top level module names in the import statements of a code cell."""
    # not ast.parse() : cells may include %magic and !shell lines
    result = []
    for from_name, import_names in IMPORT.findall(source):
        if from_name:
            result.append(from_name)
        else:
            result += re.findall(r'(?:^|,)\s*(\w+)', import_names)
    return result


def is_clone_cell(source:str) -> bool:
    return 'google.colab' in source and 'clone' in source and 'nmisp_py' in source


def find_helpers_before_clone(sources:List[str], helpers:FrozenSet[str]) -> Dict[str, int]:
    """Helpers imported before any clone cell : {module name: code cell index}"""
    result = {}
    for i, source in enumerate(sources):
        if is_clone_cell(source):
            break
        for name in get_imported_modules(source):
            if name in helpers:
                result.setdefault(name, i)
    return result


def test_helpers_and_notebooks_found():
    # otherwise the check below would pass without checking anything
    assert {'matshow', 'ode_solver'} <= HELPERS
    assert NOTEBOOKS


@pytest.mark.parametrize('path', NOTEBOOKS, ids=lambda p: p.relative_to(REPO).as_posix())
def test_helper_import_after_colab_clone_cell(path:pathlib.Path):
    cells = json.loads(path.read_text(encoding='utf-8'))['cells']
    sources = [''.join(c['source']) for c in cells if c['cell_type'] == 'code']

    missing = find_helpers_before_clone(sources, HELPERS)

    assert not missing, (
        f'{path.relative_to(REPO)} imports {sorted(missing)} without a Google Colab '
        'clone cell before it, so it would fail on Colab. Copy the cell starting with '
        '"# This cell is for the Google Colaboratory" from another notebook.'
    )


CLONE = (
    "if 'google.colab' in str(get_ipython()):\n"
    "    subprocess.run(('git', 'clone', 'https://github.com/kwlee2025cpp/nmisp_py'))\n"
)


@pytest.mark.parametrize('sources, expected', [
    ([CLONE, 'import matshow'], {}),
    (['import numpy as np'], {}),
    (['# import matshow'], {}),
    (['import matshow'], {'matshow': 0}),
    (['import matshow', CLONE], {'matshow': 0}),
    (["if 'google.colab' in str(get_ipython()):\n    pass", 'import matshow'], {'matshow': 1}),
    (['%matplotlib inline\nimport numpy as np, matshow as ms'], {'matshow': 0}),
    (['def f():\n    from matshow import matshow'], {'matshow': 0}),
])
def test_find_helpers_before_clone(sources, expected):
    assert find_helpers_before_clone(sources, frozenset({'matshow'})) == expected
