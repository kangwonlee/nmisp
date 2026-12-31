"""
Notebooks are UTF-8 files, but Python may read and write text files with the
encoding of the computer: for example CP949 on Windows in Korean.

Here the tools run in a separate Python whose default encoding is ASCII, so
Korean text fails unless the tool asks for UTF-8.
"""
import json
import os
import pathlib
import subprocess
import sys

import pytest


REPO = pathlib.Path(__file__).parent.parent.parent.absolute()
KOREAN = '이분법'


def run_with_ascii_default(*args, cwd):
    env = dict(os.environ, LC_ALL='C', PYTHONCOERCECLOCALE='0', PYTHONUTF8='0')
    return subprocess.run(
        [sys.executable, *map(str, args)],
        cwd=cwd, env=env, capture_output=True, encoding='utf-8', errors='replace',
    )


@pytest.fixture(autouse=True)
def default_must_be_ascii(tmp_path):
    p = run_with_ascii_default('-c', f"open('korean.txt', 'w').write({ascii(KOREAN)})", cwd=tmp_path)
    if 'UnicodeEncodeError' not in p.stderr:
        pytest.skip('cannot make the default encoding ASCII on this computer')


def test_add_colab_main_buttons(tmp_path):
    for command in (['init', '-q'], ['remote', 'add', 'origin', 'https://github.com/owner/repo.git']):
        subprocess.run(['git', *command], cwd=tmp_path, check=True)

    path = tmp_path / 'korean.ipynb'
    path.write_text(
        json.dumps({
            'cells': [{'cell_type': 'markdown', 'metadata': {}, 'source': [KOREAN]}],
            'metadata': {}, 'nbformat': 4, 'nbformat_minor': 4,
        }, ensure_ascii=False),
        encoding='utf-8',
    )

    p = run_with_ascii_default(REPO / 'utils' / 'add_colab_main_buttons.py', '-f', path, cwd=tmp_path)

    assert 0 == p.returncode, p.stderr

    cells = json.loads(path.read_text(encoding='utf-8'))['cells']
    assert 2 == len(cells)
    assert 'colab-badge.svg' in ''.join(cells[0]['source'])
    assert KOREAN == ''.join(cells[1]['source']).strip()


def test_cpp_source_file(tmp_path):
    # No need to build here : only the file matters
    code = (
        'import os, sys\n'
        f'sys.path.insert(0, {ascii(str(REPO))})\n'
        'from tests import get_cpp_from_ipynb as gcpp\n'
        'os.system = lambda command: 0\n'
        f'source = "``` C++\\n// Begin korean.cpp\\n// " + {ascii(KOREAN)} + "\\n```"\n'
        'gcpp.build_markdown_cpp_cell({"source": source})\n'
    )

    p = run_with_ascii_default('-c', code, cwd=tmp_path)

    assert 0 == p.returncode, p.stderr
    assert KOREAN in (tmp_path / 'korean.cpp').read_text(encoding='utf-8')


def test_find_in_notebook_files_config(tmp_path):
    (tmp_path / 'finf.cfg').write_text(
        '[control]\nverbose = False\nreplace = False\narm = False\n\n'
        f"[string]\nreplace this = '{KOREAN}'\nto this = ''\n",
        encoding='utf-8',
    )
    code = (
        'import sys\n'
        f"sys.path.insert(0, {ascii(str(REPO / 'utils'))})\n"
        'import find_in_notebook_files as fnf\n'
        f'assert {ascii(KOREAN)} == fnf.get_param([])[0]\n'
    )

    p = run_with_ascii_default('-c', code, cwd=tmp_path)

    assert 0 == p.returncode, p.stderr
