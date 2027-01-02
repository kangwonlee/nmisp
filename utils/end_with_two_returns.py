"""
Add two new lines at the end of all cells of ipynb files

Each argument is an .ipynb file or a folder.
In a folder, convert the .ipynb files in it and in its top level folders.
Without an argument, convert the .ipynb files in all top level folders of the repository.

========
Examples
========

% python utils/end_with_two_returns.py 50_ode/10_Forward_Euler.ipynb
% python utils/end_with_two_returns.py 50_ode
% python utils/end_with_two_returns.py

"""

import argparse
import os
import sys
import typing

import nbformat

sys.path.insert(0, os.path.dirname(__file__))

import nb_file_util


def get_cur_dir() -> typing.Union[str, os.PathLike]:
    return os.path.abspath(os.path.dirname(__file__))


def get_par_dir() -> typing.Union[str, os.PathLike]:
    return os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))


def gen_items(path: typing.Union[str, os.PathLike]) -> typing.Union[str, os.PathLike] :
    for item in os.listdir(path):
        path_item = os.path.abspath(os.path.join(path, item))
        assert os.path.exists(path_item), f"Missing : {path_item}"
        yield path_item


def gen_folders(path: typing.Union[str, os.PathLike]=get_par_dir()) -> typing.Union[str, os.PathLike]:
    for item in gen_items(path):
        if os.path.isdir(item):
            yield item


def gen_files(path: typing.Union[str, os.PathLike], ext: str='ipynb') -> typing.Union[str, os.PathLike]:
    for item in gen_items(path):
        if os.path.isfile(item):
            if os.path.splitext(item)[-1].endswith(ext):
                yield item


def gen_ipynb_files_above(path: typing.Union[str, os.PathLike]=None, ext:str='ipynb') -> typing.Union[str, os.PathLike]:
    if path is None:
        path = get_par_dir()

    for folder in gen_folders(path):
        for file in gen_files(folder, ext):
            yield file


def gen_cells(ipynb_file) -> nbformat.notebooknode.NotebookNode:
    nb = nbformat.read(ipynb_file, nbformat.NO_CONVERT)

    for cell in nb['cells']:
        yield cell


def get_source_from_cell(cell: nbformat.notebooknode.NotebookNode) -> str:
    return cell['source']


def add_two_returns_if_missing(cell_source: str) -> str:
    if cell_source.endswith('\n\n'):
        pass
    elif cell_source.endswith('\n'):
        cell_source += '\n'
    else:
        cell_source += '\n\n'

    return cell_source


def process_cell(cell: nbformat.notebooknode.NotebookNode) -> nbformat.notebooknode.NotebookNode:
    cell['source'] = add_two_returns_if_missing(
        get_source_from_cell(cell)
    )

    return cell


def process_file(input_ipynb_filename, output_ipynb_filename=None):

    if output_ipynb_filename is None:
        output_ipynb_filename = input_ipynb_filename

    nb = nbformat.read(input_ipynb_filename, nbformat.NO_CONVERT)

    for cell in nb['cells']:
        process_cell(cell)

    # https://stackoverflow.com/questions/38193878/how-to-create-modify-a-jupyter-notebook-from-code-python/45672031#45672031
    # A notebook may have no cell at all
    if not nb['cells'] or nb['cells'][-1].source.strip():
        nb['cells'].append(nbformat.v4.new_code_cell(""))
        nb_file_util.remove_cell_id_if_not_allowed(nb)
    else:
        nb['cells'][-1].source = ""

    nbformat.write(nb, output_ipynb_filename)


def find_notebooks(path: typing.Union[str, os.PathLike]) -> typing.List[str]:
    """
    The notebook itself, or the notebooks in a folder and in its top level folders
    """
    if os.path.isfile(path):
        return [os.path.abspath(path)] if str(path).endswith('.ipynb') else []

    if os.path.isdir(path):
        return [*gen_files(path), *gen_ipynb_files_above(path)]

    return []


def main(argv: list) -> None:
    parser = argparse.ArgumentParser(
        description="Add two new lines at the end of all cells of notebook files, in place",
    )
    parser.add_argument(
        'paths', nargs='*',
        help='.ipynb file or folder; without it, all top level folders of the repository',
    )
    args = parser.parse_args(argv)

    if args.paths:
        # check every path before changing any file
        found = {path: find_notebooks(path) for path in args.paths}
        empty = [path for path in found if not found[path]]
        if empty:
            parser.error(f"no notebook found : {', '.join(empty)}")
        # process a notebook once, even if two paths lead to it
        ipynb_files = dict.fromkeys(file for files in found.values() for file in files)
    else:
        ipynb_files = gen_ipynb_files_above()

    for ipynb_file in ipynb_files:
        print(f'processing {ipynb_file}', end=' ')
        process_file(ipynb_file)
        print('done')


if "__main__" == __name__:
    main(sys.argv[1:])
