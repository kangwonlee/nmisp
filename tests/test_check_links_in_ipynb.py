import os
import pathlib
import sys
import urllib

from typing import Dict, List, Set, Union

import pytest
import requests

test_file_path = pathlib.Path(__file__)
test_folder = test_file_path.parent.absolute()
sys.path.insert(0, str(test_folder))

import check_links_in_ipynb as cli
import ipynb_list

# type aliases
CELL = Dict[str, Union[str, Set[str]]]
IPYNB = List[CELL]

base_path = test_folder.parent.absolute()


@pytest.mark.network
def test_check_links_in_ipynb_cells_list(sample_ipynb):
    # still working on
    cli.check_links_in_ipynb_cells_list(sample_ipynb['cells'])


@pytest.fixture
def patterns() -> IPYNB:
    # patterns to test simple urls
    # including urls of images
    return [
        {
            'text': '* `gdb` is the **GNU debugger** that you can use if you compiled with `gcc` or `g++`.\n[\n[ref0](http://www.yolinux.com/TUTORIALS/GDB-Commands.html)\n, [ref1](https://www.quora.com/What-is-a-good-debugger-for-C++-programming)\n, [ref2](https://en.wikipedia.org/wiki/GNU_Debugger)\n]\n\n',
            'urls': {
                'http://www.yolinux.com/TUTORIALS/GDB-Commands.html',
                'https://www.quora.com/What-is-a-good-debugger-for-C++-programming',
                'https://en.wikipedia.org/wiki/GNU_Debugger',
            }
        },
        {
            'text': '* In case of `clang`, `lldb` would be your choice. \n[\n[ref](https://lldb.llvm.org/use/map.html)\n]\n',
            'urls': {
                'https://lldb.llvm.org/use/map.html',
            }
        },
        {
            'text': '[![CppCon moving pictures](https://i.ytimg.com/vi/PorfLSr3DDI/hqdefault.jpg)](https://www.youtube.com/user/CppCon/videos)\n\n',
            'urls': {
                'https://i.ytimg.com/vi/PorfLSr3DDI/hqdefault.jpg',
            }
        },
        {
            'text': '* You could use following [command](https://stackoverflow.com/questions/8305866/how-to-analyze-a-programs-core-dump-file-with-gdb) to analyze.<br>\n``` sh\ngdb <executable> -c <core-file>\n```',
            'urls': {
                'https://stackoverflow.com/questions/8305866/how-to-analyze-a-programs-core-dump-file-with-gdb',
            }
        },
        {
            'text':  '* Following code block is an [example](https://stackoverflow.com/questions/35656604/running-cython-in-jupyter-ipython) of the cython code.' ,
            'urls': {
                'https://stackoverflow.com/questions/35656604/running-cython-in-jupyter-ipython',
            }
        },
        {
            'text':  '* Here `%%cython` command is doing all the [plumbing](http://blog.yclin.me/gsoc/2016/07/23/Cython-IPython/) for us.\n* Under the hood, [more](https://cython.readthedocs.io/en/latest/src/userguide/source_files_and_compilation.html) is going on as we may see later.' ,
            'urls': {
                'http://blog.yclin.me/gsoc/2016/07/23/Cython-IPython/',
                'https://cython.readthedocs.io/en/latest/src/userguide/source_files_and_compilation.html',
            }
        },
        {
            'text':  ('* Cython can call C/C++ functions as follows.\n'
                    '[[ref0](https://cython.readthedocs.io/en/latest/src/userguide/external_C_code.html)]\n'
                    ', [[ref1](https://stackoverflow.com/questions/37426534/how-can-i-import-an-external-c-function-into-an-ipython-notebook-using-cython)]\n'
                    ', [[ref2](https://stackoverflow.com/questions/19260253/cython-compiling-error-multiple-definition-of-functions)]\n'
                    ', [[ref3](https://media.readthedocs.org/pdf/cython/stable/cython.pdf)]\n'
                    ', [[ref4](http://www.scipy-lectures.org/advanced/interfacing_with_c/interfacing_with_c.html)]\n'
                    ' \n'
                    ' '
            ) ,
            'urls': {
                'https://cython.readthedocs.io/en/latest/src/userguide/external_C_code.html',
                'https://stackoverflow.com/questions/37426534/how-can-i-import-an-external-c-function-into-an-ipython-notebook-using-cython',
                'https://stackoverflow.com/questions/19260253/cython-compiling-error-multiple-definition-of-functions',
                'https://media.readthedocs.org/pdf/cython/stable/cython.pdf',
                'http://www.scipy-lectures.org/advanced/interfacing_with_c/interfacing_with_c.html',
            }
        },
        {
            'text':  '* Nowadays in late 2010s, there is an open source project of [**python-control**](https://github.com/python-control/).' ,
            'urls': {
                'https://github.com/python-control/',
            }
        },
        {
            'text':  '* One of the challenges is a numerical library named [**Slycot**](https://github.com/python-control/Slycot) mostly in Fortran.' ,
            'urls': {
                'https://github.com/python-control/Slycot',
            }
        },
        {
            'text':  '* Please refer to [**python-control**](https://github.com/python-control/python-control) and [**Slycot**](https://github.com/python-control/Slycot) for more information.' ,
            'urls': {
                'https://github.com/python-control/python-control',
                'https://github.com/python-control/Slycot',
            }
        },
    ]


def test_get_re_markdown_simple_link(patterns):
    # get regular expression under test
    r = cli.get_re_markdown_simple_link()

    # pattern loop
    for d in patterns:
        # see if found pattens are all correct
        assert d['urls'] == set(r.findall(d['text'])), (
            # assert message
            f"\nexpected: {d['urls']}\n"
            f"found: {set(r.findall(d['text']))}"
        )


@pytest.fixture
def cell_list_re_pattern_test_image_with_links() -> IPYNB:
    return [
        {
            'text': '[![alt text](image_link)](link_here)\n\n',
            'urls': {
                'link_here',
            }
        },
    ]


def test_get_re_markdown_image_link(cell_list_re_pattern_test_image_with_links):
    # get regular expression under test
    r = cli.get_re_markdown_image_link()

    # pattern loop
    for d in cell_list_re_pattern_test_image_with_links:
        # see if found pattens are all correct
        assert d['urls'] == set(r.findall(d['text'])), (
            # assert message
            f"\nexpected: {d['urls']}\n"
            f"found: {set(r.findall(d['text']))}"
        )


@pytest.fixture
def sample_ipynb() -> IPYNB:
    # raw ipynb file
    # need to join source into a single string
    sample = {
    "cells": [
    {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "# Introducing `gdb`"
    ]
    },
    {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "* `gdb` is the **GNU debugger** that you can use if you compiled with `gcc` or `g++`.\n",
        "[\n",
        "[ref0](http://www.yolinux.com/TUTORIALS/GDB-Commands.html)\n",
        ", [ref1](https://www.quora.com/What-is-a-good-debugger-for-C++-programming)\n",
        ", [ref2](https://en.wikipedia.org/wiki/GNU_Debugger)\n",
        "]\n",
        "\n"
    ]
    },
    {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "* In case of `clang`, `lldb` would be your choice. \n",
        "[\n",
        "[ref](https://lldb.llvm.org/use/map.html)\n",
        "]\n"
    ]
    },
    {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "## Basic use"
    ]
    },
    {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "* To use `gdb`, please add `-g` option to comile.  "
    ]
    },
    {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "* For example, to build the executable file for `test.c` source file including debug information, following command can be one possible option.\n",
        "\n",
        "``` sh\n",
        "g++ -Wall -g test.c -o a.out\n",
        "gdb a.out\n",
        "```\n",
        "\n"
    ]
    },
    {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "* Please see following table for several gdb commands:"
    ]
    },
    {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "| command | expected behavior | example |\n",
        "|:-------:|:-------:|:-------:|\n",
        "| `help` | Show help | `help`<br>`help running` |\n",
        "| `quit` | Exit `gdb` | `quit`<br>`q` |\n",
        "| `apropos <word>` | Search for word in help | `apropos python` |\n",
        "| `info args` | List program commandline arguments | `info args`<br>`i args` |\n",
        "| `info breakpoints` | List breakpoints | `info breakpoints`<br>`i breakpoints` |\n",
        "| `start` | Start the executable and stop at the first line | `start` |\n",
        "| `break <location>` | Set a breakpoint at the location | `break main`<br>`b main`<br>`break 17`<br>`break Matrix::add` |\n",
        "| `run` | Start program execution | `run`<br>`r`<br>`run a.out a b c`<br>`run output.txt`<br>`run input.txt output.txt` |\n",
        "| `break +<n>`<br>`break -<n>` | Set a breakpoint at n lines after or before | `break +1`<br>`break -1` |\n",
        "| `break *<address>` | Set a breakpoint at an instruction address | `break *0x555555554f77` |\n",
        "| `step` | Step *into* next line(s) of code | `step`<br>`s`<br>`s 3` |\n",
        "| `next` | Step *over* next line(s) of code | `next`<br>`n`<br>`n 3` |\n",
        "| `stepi`<br>`si`<br>`nexti`<br>`ni` | `step` and `next` for assembly instruction level | `stepi`<br>`si`<br>`nexti`<br>`ni`<br>... |\n",
        "| `continue` | Continue running the program until the next breakpoint | `continue`<br>`c` |\n",
        "| `continue <n>` | Continue running the program ignoring current breakpoint *n* times | `continue 19`<br>`c 200` |\n",
        "| `finish` | Continue to the end of function | `finish` |\n",
        "| `until <location>` | Continue to the *location* | `until 17`<br>`until add`<br>`until 0x555555554f77` |\n",
        "| `where` | Line number and function name | `where` |\n",
        "| `print <memory>` | Print content of the *memory* | `print argn`<br>`p argn`<br>`p/x argv`<br>`p/d argv` |\n",
        "| `x <address>` | Check the content of the memory at a location | `x/4dw 0x555555554f77` |\n",
        "\n"
    ]
    },
    {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "## More idea"
    ]
    },
    {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "* Following video presents some more idea on using `gdb`.\n",
        "\n"
    ]
    },
    {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "[![CppCon moving pictures](https://i.ytimg.com/vi/PorfLSr3DDI/hqdefault.jpg)](https://www.youtube.com/user/CppCon/videos)\n",
        "\n"
    ]
    },
    {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "| command | expected behavior | example |\n",
        "|:-------:|:-------:|:-------:|\n",
        "| `gdb --tui` | Start `gdb` in *Text User Interface* mode | `gdb a.out --tui` |\n",
        "| <kbd>X</kbd>+<kbd>A</kbd> | Start *Text User Interface* mode | <kbd>X</kbd>+<kbd>A</kbd> |\n",
        "| <kbd>L</kbd> | Refresh screen | <kbd>L</kbd> |\n",
        "| <kbd>X</kbd>+<kbd>2</kbd> | Add another window<br>or toggle through display options | <kbd>X</kbd>+<kbd>2</kbd> |\n",
        "| `tui reg general` | Show general purpose registers | `tui reg general` |\n",
        "| <kbd>Ctrl</kbd>+<kbd>P</kbd>/<kbd>N</kbd> | Scroll command window upward/downward | <kbd>Ctrl</kbd>+<kbd>P</kbd>/<kbd>N</kbd> |\n",
        "\n"
    ]
    },
    {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "| command | expected behavior | example |\n",
        "|:-------:|:-------:|:-------:|\n",
        "| `python` | Start built-in python interpreter | `python`<br>`python print('Hi')` |\n",
        "| `python print(gdb.breakpoints())` | Show breakpoints | `python print(gdb.breakpoints())` |\n",
        "| `python gdb.Breakpoints(<location>)` | Create a breakpoint | `python gdb.Breakpoints('7')` |\n",
        "\n"
    ]
    },
    {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "| command | expected behavior | example |\n",
        "|:-------:|:-------:|:-------:|\n",
        "| `reverse-stepi` | Backstep assembly instruction | `reverse-stepi` |\n",
        "| `reverse-continue` | Backward continue until a breakpoint | `reverse-continue` |\n",
        "\n"
    ]
    },
    {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "## When *core* was dumped"
    ]
    },
    {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "* Sometimes your C/C++ program would crash and the *core* might have been *dump*ed."
    ]
    },
    {
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "* You could use following [command](https://stackoverflow.com/questions/8305866/how-to-analyze-a-programs-core-dump-file-with-gdb) to analyze.<br>\n",
        "``` sh\n",
        "gdb <executable> -c <core-file>\n",
        "```"
    ]
    },
    {
    "cell_type": "code",
    "metadata": {},
    "outputs": [],
    "source": []
    }
    ],
    "metadata": {
    "kernelspec": {
    "display_name": "Python 3",
    "language": "python",
    "name": "python3"
    },
    "language_info": {
    "codemirror_mode": {
        "name": "ipython",
        "version": 3
    },
    "file_extension": ".py",
    "mimetype": "text/x-python",
    "name": "python",
    "nbconvert_exporter": "python",
    "pygments_lexer": "ipython3",
    "version": "3.6.5"
    }
    },
    "nbformat": 4,
    "nbformat_minor": 2
    }

    # joining the source code parts of the raw ipynb
    for i in range(len(sample['cells'])):
        sample['cells'][i]['source'] = ''.join(sample['cells'][i]['source'])

    return sample


@pytest.fixture
def good_cell():
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": ''.join([
            "[ref0](http://www.google.com)\n",
            "\n"
        ])
    }


@pytest.fixture
def fail_cell():
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": ''.join([
            "[ref0](https://en.wikipedia.org/wiki/New_and_delete_&#40;C%2B%2B&#41;)\n",
            "\n"
        ])
    }


@pytest.mark.network
def test_check_link__success(good_cell):
    r = cli.get_re_markdown_simple_link()
    cli.check_link_in_cell(good_cell, r)


@pytest.mark.network
def test_check_link__fail(fail_cell):
    r = cli.get_re_markdown_simple_link()
    with pytest.raises((urllib.error.URLError, requests.exceptions.HTTPError)):
        cli.check_link_in_cell(fail_cell, r)


def test_check_link__skips_non_web_links(monkeypatch):
    """anchors, relative paths and scheme-less links must not be fetched (offline)"""
    def no_fetch(*args, **kwargs):
        raise AssertionError(f"unexpected fetch {args} {kwargs}")

    monkeypatch.setattr(cli.requests, 'get', no_fetch)
    cell = {
        "cell_type": "markdown",
        "metadata": {},
        "source": (
            "[a](#about-lebesgue)\n"
            "[b](030_Classification_Optimization.ipynb)\n"
            "[c](../README.md)\n"
            "[d](www.example.com/page)\n"
            "[e](mailto:someone@example.com)\n"
        ),
    }
    cli.check_link_in_cell(cell, cli.get_re_markdown_simple_link(), [])


class FakeResponse:
    def __init__(self, status_code:int):
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(f"{self.status_code}")


@pytest.mark.parametrize(
    "url",
    (
        "https://www.quora.com/What-is-a-good-debugger-for-C++-programming",
        "https://www.anaconda.com/download/",
    ),
)
@pytest.mark.parametrize("status_code", (403, 429))
def test_check_link__bot_blocked_host_warns(monkeypatch, status_code, url):
    """403 / 429 from a bot-blocking host is a warning, not a failure (offline)"""
    monkeypatch.setattr(cli.requests, 'get', lambda *a, **k: FakeResponse(status_code))
    cell = {
        "cell_type": "markdown",
        "metadata": {},
        "source": f"[q]({url})\n",
    }
    with pytest.warns(UserWarning, match=cli.BOT_BLOCKED_PREFIX):
        cli.check_link_in_cell(cell, cli.get_re_markdown_simple_link(), [])


@pytest.mark.parametrize(
    "url, status_code",
    (
        ("https://stackoverflow.com/questions/0/no-such-question", 404),
        ("https://www.anaconda.com/no-such-page", 404),
        ("https://www.example.com/blocked", 403),
    ),
)
def test_check_link__other_errors_still_fail(monkeypatch, url, status_code):
    """404 from a bot-blocking host, or 403 from any other host, still fails (offline)"""
    monkeypatch.setattr(cli.requests, 'get', lambda *a, **k: FakeResponse(status_code))
    cell = {"cell_type": "markdown", "metadata": {}, "source": f"[x]({url})\n"}
    with pytest.raises(requests.exceptions.HTTPError):
        cli.check_link_in_cell(cell, cli.get_re_markdown_simple_link(), [])


def test_check_link__429_from_any_host_warns(monkeypatch):
    """429 is rate limiting, not a broken link, whatever the host (offline)"""
    monkeypatch.setattr(cli.requests, 'get', lambda *a, **k: FakeResponse(429))
    cell = {
        "cell_type": "markdown",
        "metadata": {},
        "source": "[b](http://tipstrickshowtos.blogspot.com/2012/04/how-to-render-argmax-argmin-operator-in.html)\n",
    }
    with pytest.warns(UserWarning, match=cli.BOT_BLOCKED_PREFIX):
        cli.check_link_in_cell(cell, cli.get_re_markdown_simple_link(), [])


@pytest.fixture
def fake_get(monkeypatch):
    """
    requests.get() gives the listed answers in order: an exception is raised, a
    number becomes a response with that status code. Waits are recorded, not slept.
    """
    def install(*answers):
        left, waits = list(answers), []

        def get(*args, **kwargs):
            answer = left.pop(0)
            if isinstance(answer, Exception):
                raise answer
            return FakeResponse(answer)

        monkeypatch.setattr(cli.requests, 'get', get)
        monkeypatch.setattr(cli.time, 'sleep', waits.append)
        return left, waits

    return install


EXAMPLE_CELL = {
    "cell_type": "markdown",
    "metadata": {},
    "source": "[x](https://www.example.com/page)\n",
}


@pytest.mark.parametrize(
    "problem",
    (
        requests.exceptions.ConnectTimeout("slow"),
        requests.exceptions.ReadTimeout("slow"),
        requests.exceptions.ConnectionError("refused"),
        503,
    ),
)
def test_check_link__temporary_problem_is_retried(fake_get, problem):
    """a link that answers on the third attempt passes (offline)"""
    left, waits = fake_get(problem, problem, 200)
    cli.check_link_in_cell(EXAMPLE_CELL, cli.get_re_markdown_simple_link(), [])
    assert left == []
    assert waits == list(cli.RETRY_WAITS)


@pytest.mark.parametrize(
    "problem, expected",
    (
        (requests.exceptions.ConnectTimeout("dead"), requests.exceptions.ConnectTimeout),
        (503, requests.exceptions.HTTPError),
    ),
)
def test_check_link__lasting_problem_still_fails(fake_get, problem, expected):
    """a site that never answers still fails, after three attempts (offline)"""
    left, _ = fake_get(problem, problem, problem)
    with pytest.raises(expected):
        cli.check_link_in_cell(EXAMPLE_CELL, cli.get_re_markdown_simple_link(), [])
    assert left == []


def test_check_link__404_is_not_retried(fake_get):
    """a missing page fails at the first attempt (offline)"""
    left, waits = fake_get(404, 200)
    with pytest.raises(requests.exceptions.HTTPError):
        cli.check_link_in_cell(EXAMPLE_CELL, cli.get_re_markdown_simple_link(), [])
    assert left == [200]
    assert waits == []


def test_check_link__calls_do_not_share_tested_links(fake_get):
    """without a just_tested list, a second call checks the link again (offline)"""
    left, _ = fake_get(200, 404)
    r = cli.get_re_markdown_simple_link()
    cli.check_link_in_cell(EXAMPLE_CELL, r)
    with pytest.raises(requests.exceptions.HTTPError):
        cli.check_link_in_cell(EXAMPLE_CELL, r)
    assert left == []


def test_get_header__descriptive_user_agent():
    ua = cli.get_header()['User-Agent']
    assert 'nmisp' in ua
    assert 'https://github.com/kangwonlee/nmisp' in ua
    assert '@' not in ua
    assert 'Mozilla' not in ua


# https://docs.pytest.org/en/latest/example/parametrize.html
@pytest.mark.network
@pytest.mark.parametrize(
    "filename", ipynb_list.get_filename_tuple(
        os.path.abspath(
            os.environ.get('TEST_IPYNB_FOLDER', '')
        )
    ),
)
def test_links_in_ipynb_file(filename):
    print('test() : %s' % filename)
    assert os.path.exists(filename), f"File Not Found {filename}"
    cli.check_links_in_ipynb(pathlib.Path(filename))


if "__main__" == __name__:
    pytest.main([__file__])
