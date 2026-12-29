"""
Links from a notebook or a .md file to another file of this repository.

The monthly link check needs the network and skips these: relative links, and in
CI the GitHub links. Without this test, moving or renaming a notebook could leave
broken links behind. No network needed: it looks for the file on the disk.
"""
import json
import pathlib
import re
import urllib.parse

from typing import List, Optional

import pytest


REPO = pathlib.Path(__file__).resolve().parent.parent

# Named folders only: CI may keep a virtual environment inside the repo
FILES = sorted(
    path
    for pattern in (
        '*.md', '[0-9][0-9]_*/*.md', '[0-9][0-9]_*/*.ipynb', 'tutorial/*.md', 'tutorial/*.ipynb',
    )
    for path in REPO.glob(pattern)
)

# [text](url) and ![text](url)
MARKDOWN_LINK = re.compile(r'\]\(\s*<?([^)\s>]+)')
# <a href="url"> and <img src="url">
HTML_LINK = re.compile(r'(?:src|href)\s*=\s*["\']([^"\']+)')

# Addresses of files in this repository on the web, with branch and path
OWN_URL = re.compile(
    r'https?://(?:'
    r'github\.com/kangwonlee/nmisp/(?:blob|tree|raw)'
    r'|colab\.research\.google\.com/github/kangwonlee/nmisp/blob'
    r'|raw\.githubusercontent\.com/kangwonlee/nmisp'
    r')/([^/]+)/(.*)'
)


def get_markdown(path:pathlib.Path) -> str:
    text = path.read_text(encoding='utf-8')
    if '.ipynb' == path.suffix:
        text = '\n'.join(
            ''.join(cell['source'])
            for cell in json.loads(text)['cells'] if 'markdown' == cell['cell_type']
        )
    return text


def get_own_path(url:str, folder:pathlib.Path) -> Optional[pathlib.Path]:
    """Where the linked file must be on the disk; None if the link goes elsewhere."""
    own = OWN_URL.match(url)
    if own:
        # a work branch disappears after its merge, and the link with it
        assert 'main' == own.group(1), f'link to a branch other than main : {url}'
        folder, url = REPO, own.group(2)

    parsed = urllib.parse.urlparse(url)
    if parsed.scheme or parsed.netloc or not (parsed.path or own):
        # another site, or a section of the same page
        return None

    return folder / urllib.parse.unquote(parsed.path)


def get_missing(text:str, folder:pathlib.Path) -> List[str]:
    """Links in the text to files that do not exist."""
    result = []
    for url in MARKDOWN_LINK.findall(text) + HTML_LINK.findall(text):
        path = get_own_path(url, folder)
        if path is not None and not path.exists():
            result.append(url)
    return result


def test_files_found():
    # otherwise the test below would pass without checking anything
    assert {'.md', '.ipynb'} == {path.suffix for path in FILES}


@pytest.mark.parametrize('path', FILES, ids=lambda path: path.relative_to(REPO).as_posix())
def test_linked_files_exist(path:pathlib.Path):
    missing = get_missing(get_markdown(path), path.parent)

    assert not missing, f'{path.relative_to(REPO)} : no such file : {missing}'


GITHUB = 'https://github.com/kangwonlee/nmisp/blob/'
COLAB = 'https://colab.research.google.com/github/kangwonlee/nmisp/blob/'


@pytest.mark.parametrize('link', [
    '[a](no_such_file.ipynb)',
    '![a](no_such_image.png)',
    '<img src="no_such_image.png">',
    f'[a]({GITHUB}main/no_such_file.ipynb)',
    f'[![Colab](https://colab.research.google.com/assets/colab-badge.svg)]({COLAB}main/no_such_file.ipynb)',
])
def test_get_missing__no_such_file__found(link:str):
    assert 1 == len(get_missing(link, REPO))


@pytest.mark.parametrize('link', [
    '[a](README.md)',
    '[a](README.md#a-section)',
    '[a](tests)',
    f'[a]({GITHUB}main/README.md?raw=true)',
    '[a](#a-section)',
    '[a](https://example.com/no_such_file.ipynb)',
    '[a](mailto:someone@example.com)',
])
def test_get_missing__file_exists_or_link_goes_elsewhere__empty(link:str):
    assert not get_missing(link, REPO)


def test_get_missing__work_branch__error():
    with pytest.raises(AssertionError, match='branch other than main'):
        get_missing(f'[a]({GITHUB}some-branch/README.md)', REPO)
