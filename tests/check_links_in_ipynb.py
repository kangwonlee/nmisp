import functools
import os
import pathlib
import re
import time
import urllib.parse as up
import warnings
from typing import Dict, List, Optional

import nbformat
import requests


def is_cell_markdown(cell):
    """
    Is the ipynb cell Markdown?
    """
    return cell['cell_type'].strip().lower().startswith('markdown')


@functools.lru_cache(maxsize=1)
def get_re_markdown_simple_link():
    """
    Regular Expression to find markdown urls
    [text](url)
    """
    return re.compile(r'\[.+?\]\((.+?)\)')


@functools.lru_cache(maxsize=1)
def get_re_markdown_image_link():
    """
    Regular Expression to find urls linked to images
    [![text](image url)](url)
    """
    return re.compile(r'\[\!\[.+?\]\(.+?\)\]\((.+?)\)')


def check_link_in_cell(cell, r, just_tested:Optional[List[str]]=None):
    """
    cell : ipynb cell
    r : regex. return value from get_re_markdown_simple_link() or get_re_markdown_image_link()
    just_tested : urls to skip; urls found here are added to it. None starts an empty list.
    """
    if just_tested is None:
        just_tested = []

    # url match loop
    for m in r.finditer(cell['source']):
        # try to open url part of the match

        url = up.unquote(m.group(1))

        if url in just_tested:
            continue

        just_tested.append(url)

        parsed = up.urlparse(url)

        if not is_checkable_url(parsed):
            # anchors (#sec), relative paths (other.ipynb) and scheme-less links
            # are not web URLs; requests would raise MissingSchema on them
            continue

        if (
            (os.environ.get('CI', 'false').lower() == 'true') and
            parsed.netloc.endswith('github.com')
        ):
            # GitHub links can be rate-limited for unauthenticated requests from CI runners
            continue

        if needs_browser_header(parsed):
            header = get_browser_header()
        else:
            header = get_header()

        req = get_with_retries(url, header)
        if is_bot_blocked(parsed, req.status_code):
            # these hosts refuse automated clients whatever the User-Agent;
            # a 403 / 429 from them says nothing about the link, so warn instead of fail
            # a built-in category: pytest-xdist sends warnings from its workers to the
            # controller by class path, and the controller cannot import this module
            warnings.warn(
                f"{BOT_BLOCKED_PREFIX} {parsed.netloc} answered {req.status_code}"
                f" to the link checker; not checked: {url}",
                UserWarning,
            )
            continue

        # https://2.python-requests.org/en/master/user/quickstart/#response-status-codes
        req.raise_for_status()


# seconds to wait before the second and the third attempt
RETRY_WAITS = (5, 15)

# gateway errors and "service unavailable": often gone a few seconds later
TEMPORARY_STATUS_CODES = (502, 503, 504)


def get_with_retries(url:str, header:Dict[str, str]) -> requests.Response:
    """
    Try again after a connection failure, a timeout or a temporary server error:
    one slow moment of one site must not fail the monthly check.
    Any other answer (200, 404, 403, 429, ...) is returned at once. A problem that
    lasts through the last attempt is raised or returned, so the link still fails.
    """
    for wait in (*RETRY_WAITS, None):
        try:
            req = requests.get(
                url,
                # (connect, read) in seconds
                timeout=(20, 60),
                headers=header,
                allow_redirects=True,
            )
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as e:
            if wait is None:
                raise
            problem = type(e).__name__
        else:
            if wait is None or req.status_code not in TEMPORARY_STATUS_CODES:
                return req
            problem = req.status_code

        print(f"{problem} from {url}; next attempt in {wait} s")
        time.sleep(wait)


# prefix of the UserWarning for a link on a host that blocks bots
BOT_BLOCKED_PREFIX = "bot-blocked:"


def is_bot_blocked(parsed, status_code:int) -> bool:
    """
    429 (rate limited) from any host: it says nothing about the link, and a
    shared CI runner IP can be sent to e.g. Google's "sorry" page from blogspot.
    403 from a host known to block automated clients.
    Any other status (404, 5xx, 403 elsewhere) still fails.
    """
    if status_code == 429:
        return True
    return (status_code == 403) and parsed.netloc.endswith((
        'quora.com',
        'stackoverflow.com',
        'stackexchange.com',
        'askubuntu.com',
        'realpython.com',
        'towardsdatascience.com',
        'medium.com',
        'www.anaconda.com',  # Cloudflare blocks some networks, even a real browser (2026-12)
    ))


def needs_browser_header(parsed) -> bool:
    # hosts that previously got a browser User-Agent; kept as before (minus Wikimedia,
    # which asks for a descriptive one). Some of them still 403 bots regardless.
    return parsed.netloc.endswith((
        'medium.com',
        'stackoverflow.com',
        'askubuntu.com',
        'stackexchange.com',
        'towardsdatascience.com',
        'hanbit.co.kr',  # 403 to non-browser agents (2026-12)
    ))


def is_checkable_url(parsed) -> bool:
    """
    Only absolute http(s) URLs are fetched.
    """
    return parsed.scheme.lower() in ('http', 'https') and bool(parsed.netloc)


def check_links_in_ipynb(ipynb_file_path:pathlib.Path):
    """
    filename : path to an ipynb file
    """
    check_links_in_ipynb_cells_list(
        nbformat.read(
            ipynb_file_path,
            nbformat.NO_CONVERT,
        )['cells']
    )


def check_links_in_ipynb_cells_list(cells_list):
    """
    cells_list : ipynb notebook's cells

    >>> with open(filename, encoding='utf-8') as ipynb:
        nb = nbformat.read(ipynb, nbformat.NO_CONVERT)
    >>> check_links_in_ipynb_cells_list(nb['cells'])
    """

    just_tested = []

    # cell loop
    for cell in filter(is_cell_markdown, cells_list):
        # see if the cell has links
        # https://stackoverflow.com/questions/16778435/python-check-if-website-exists

        # check simple urls
        check_link_in_cell(cell, get_re_markdown_simple_link(), just_tested)
        # check urls linked to
        check_link_in_cell(cell, get_re_markdown_image_link(), just_tested)


@functools.lru_cache()
def get_header() -> Dict[str, str]:
    # A descriptive User-Agent with a contact URL, per the Wikimedia User-Agent policy
    # https://meta.wikimedia.org/wiki/User-Agent_policy
    # Generic (python-requests/x) and spoofed browser agents get 403 / 429 from Wikimedia.
    return {
        "User-Agent": (
            "nmisp-link-checker/1.0 "
            "(+https://github.com/kangwonlee/nmisp) "
            f"python-requests/{requests.__version__}"
        )
    }


@functools.lru_cache()
def get_browser_header() -> Dict[str, str]:
    # How to use Python requests to fake a browser visit a.k.a and generate User Agent,
    # https://stackoverflow.com/a/27652558
    return {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/114.0.0.0 Safari/537.36"
        )
    }
