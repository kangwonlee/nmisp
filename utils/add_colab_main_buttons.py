# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "beautifulsoup4",
#     "lxml",
#     "nbformat",
# ]
# ///
import argparse
import copy
import functools
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.parse as up


from typing import Dict, List, Tuple


import bs4


# Colab badges always open the notebook on main, whichever branch the hook
# or CI runs on: a badge pointing at a feature branch breaks once that branch
# is merged and deleted, and rewriting every badge on each branch push made
# 76 unrelated notebooks show up in feature-branch diffs.
BADGE_BRANCH = "main"

BUTTON_IMG_URL = "https://colab.research.google.com/assets/colab-badge.svg"

# the button image, with the link around it if there is one
BUTTON_IMG_PATTERN = r'<img\b[^>]*' + re.escape(BUTTON_IMG_URL) + r'[^>]*>'
BUTTON_RE = re.compile(
    r'<a\b[^>]*>\s*' + BUTTON_IMG_PATTERN + r'\s*</a>|' + BUTTON_IMG_PATTERN
)


import recursively_convert_units as rsc
import find_in_notebook_files as nbf


def main(argv):
    parsed = parse_argv(argv)

    if parsed.file is not None:
        # a wrong path must not fall back to every notebook in the repository
        if not parsed.file.is_file():
            sys.exit(f"not a file : {parsed.file}")
        proc_file(parsed.file)
    else:
        if not parsed.directory.is_dir():
            sys.exit(f"not a folder : {parsed.directory}")
        proc_dir(parsed.directory)


def parse_argv(argv:List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser()

    # Just in case to process only one file
    parser.add_argument('-f', "--file", required=False, type=pathlib.Path)
    # Just in case to process only one folder
    parser.add_argument('-d', "--directory", required=False, type=pathlib.Path, default=get_proj_root())

    return parser.parse_args(argv[1:])


def proc_dir(root:str=None):
    for full_path in rsc.iter_ipynb(root):
        proc_file(full_path)


def proc_file(full_path:str):
    notebook = nbf.NotebookFile(full_path)
    cells = list(notebook.gen_cells())

    # a notebook may have no cell at all
    first_cell = cells[0] if cells else {"cell_type": None}
    union_cell = copy.deepcopy(first_cell)
    union_cell.update(get_colab_button_cell(full_path))

    b_write = False

    if first_cell == union_cell:
        # already has the correct button
        pass
    elif has_button_img(first_cell):
        b_write = True
        other_text = remove_button(first_cell["source"])
        notebook.overwrite_cell(0, get_colab_button_cell(full_path))
        if other_text:
            # the author wrote something next to the button : keep it in its own cell
            notebook.insert_cell(1, {"cell_type": "markdown", "metadata": {}, "source": other_text})
    else:
        b_write = True
        notebook.insert_cell(0, get_colab_button_cell(full_path))

    # remove all ids
    b_write |= notebook.remove_cell_id_from_nodes()

    notebook.assert_no_ids()

    # remove all trailing whitespaces
    b_write |= notebook.remove_blank_spaces_from_nodes()

    # check the result, not the input : cell ids and the format may not match before the cleanup
    notebook.validate()

    ipynb_path = pathlib.Path(full_path)

    if b_write:
        notebook.write(full_path)

    ipynb_json = json.loads(ipynb_path.read_text(encoding='utf-8'))

    assert_id_not_in(ipynb_json["cells"])


def assert_id_not_in(cells, allowed_id=("view-in-github",)) -> bool:
    for c in cells:
        assert "id" not in c
        if "id" in c.get("metadata"):
            assert c["metadata"]["id"] in allowed_id


def get_github_username_repo(full_path:str) -> Tuple[str]:
    return get_github_username_repo_folder(
        os.path.dirname(full_path)
    )


@functools.lru_cache()
def get_github_username_repo_folder(ipynb_path:str) -> Tuple[str, str]:
    url = subprocess.check_output(
        ("git", "remote", "get-url", "origin"),
        cwd=ipynb_path,
        encoding='utf-8',
    ).strip()
    return parse_git_remote_url(url)


# scp-style SSH URL: [user@]host:path  (no ://)
SSH_REMOTE_RE = re.compile(r'^[\w.+-]+@[\w.-]+:(?P<path>.+)$')


def parse_git_remote_url(url:str) -> Tuple[str, str]:
    """Return (owner, repo) from an HTTPS or SSH/scp-style git remote URL.

    Handles:
      https://github.com/owner/repo.git
      https://github.com/owner/repo
      git@github.com:owner/repo.git
      ssh://git@github.com/owner/repo.git
    """
    url = url.strip()

    m = SSH_REMOTE_RE.match(url) if '://' not in url else None
    if m is not None:
        path = m.group('path')
    else:
        path = up.urlparse(url).path.lstrip('/')

    owner, _, repo = path.partition('/')
    repo = os.path.splitext(repo)[0]  # strip trailing .git
    return owner, repo


def is_markdown(cell:Dict) -> bool:
    return "markdown" == cell["cell_type"]


def metadata_correct(cell:Dict) -> bool:
    metadata = cell.get("metadata", {})

    first = ("view-in-github" == metadata.get("id"))
    second = ("text" == metadata.get("colab_type"))

    return (first and second)


def has_button_img(cell:Dict) -> bool:
    result = False

    if is_markdown(cell):
        soup = bs4.BeautifulSoup(cell["source"], features="lxml")
        if soup.img is not None:
            result = soup.img.get("src") == BUTTON_IMG_URL

    return result


def remove_button(source:str) -> str:
    """Return the text of a cell without its Colab button."""
    return BUTTON_RE.sub('', source).strip()


@functools.lru_cache()
def get_proj_root() -> pathlib.Path:
    '''
    Cache version of rsc.get_proj_root()
    '''
    return rsc.get_proj_root()


def get_rel_path(full_path:str) -> str:
    return os.path.relpath(full_path, get_proj_root())


def get_colab_link(full_path:str, github_id:str=None, repo:str=None, branch:str=None) -> str:

    if (github_id is None) or (repo is None):
        github_id, repo = get_github_username_repo(full_path)

    if (branch is None):
        branch = BADGE_BRANCH

    rel_path = get_rel_path(full_path)
    rel_path_list = rel_path.split(os.sep)
    result = up.urlunparse(
        (
            "https",
            "colab.research.google.com",
            '/'.join(
                ["github", github_id, repo, "blob", branch] + rel_path_list,
            ),
            None,
            None,
            None,
        )
    )
    return result


def get_button_img_tag() -> str:
    return f'''<img src="{BUTTON_IMG_URL}" alt="Open In Colab"/>'''


def get_colab_button_cell(full_path:str,) -> Dict:
    result = {
        "cell_type": "markdown",
        "metadata": {
            "id": "view-in-github",
            "colab_type" : "text",
        },
        "source": (
            f'''<a href="{get_colab_link(full_path)}" target="_parent">'''
            + get_button_img_tag() +
            '''</a>'''
        ),
    }
    return result


if "__main__" == __name__:
    main(sys.argv)
