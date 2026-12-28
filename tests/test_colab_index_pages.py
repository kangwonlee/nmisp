"""
Each lesson folder has a link-page.md with one Google Colab badge per notebook.

The pages are edited by hand, so they can fall behind when a notebook is added,
renamed or removed (#446). README.md points to every page.
"""
import pathlib
import re
import urllib.parse

from typing import List

import pytest


REPO = pathlib.Path(__file__).resolve().parent.parent
PAGE_NAME = 'link-page.md'
COLAB = re.compile(
    r'\]\(https://colab\.research\.google\.com/github/kangwonlee/nmisp/blob/main/([^)\s]+\.ipynb)\)'
)

# Lesson folders only: CI may keep a virtual environment inside the repo
FOLDERS = sorted(
    {path.parent for path in REPO.glob('[0-9][0-9]_*/*.ipynb')}
    | {path.parent for path in REPO.glob('tutorial/*.ipynb')}
)


def get_colab_paths(text:str) -> List[str]:
    """Repository paths of the notebooks that the Colab badges open."""
    return [urllib.parse.unquote(path) for path in COLAB.findall(text)]


def test_folders_found():
    # otherwise the tests below would pass without checking anything
    assert FOLDERS


def test_get_colab_paths():
    url = 'https://colab.research.google.com/github/kangwonlee/nmisp/blob/main/'
    assert get_colab_paths(
        f'| 1 | a | [![b](https://c/d.svg)]({url}10_a/b%20c.ipynb) |\n'
        f'| 2 | d | [e](https://github.com/x/y.ipynb) |\n'
    ) == ['10_a/b c.ipynb']


@pytest.mark.parametrize('folder', FOLDERS, ids=lambda folder: folder.name)
def test_index_page_matches_notebooks(folder:pathlib.Path):
    page = folder / PAGE_NAME
    assert page.is_file(), f'{folder.name} has notebooks but no {PAGE_NAME}'

    listed = get_colab_paths(page.read_text(encoding='utf-8'))
    here = {path.relative_to(REPO).as_posix() for path in folder.glob('*.ipynb')}

    assert not here - set(listed), f'add to {folder.name}/{PAGE_NAME}'
    # a page may also point to a notebook of another folder
    dead = [path for path in listed if not (REPO / path).is_file()]
    assert not dead, f'no such notebook : fix or remove in {folder.name}/{PAGE_NAME}'
    assert len(listed) == len(set(listed)), f'listed twice in {folder.name}/{PAGE_NAME}'


@pytest.mark.parametrize('folder', FOLDERS, ids=lambda folder: folder.name)
def test_readme_points_to_index_page(folder:pathlib.Path):
    readme = (REPO / 'README.md').read_text(encoding='utf-8')
    assert f']({folder.name}/{PAGE_NAME})' in readme, f'add {folder.name} to README.md'
