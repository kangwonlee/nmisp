"""
Importing sympy example a .py file into a Jupyter notebook file.
Following pattern appears repeatedly:
    print("<sympy cmd> %s" % <sympy md>)

This script aims to convert each of such line into an independent cell.

========
Examples
========

% python utils/separate_print.py first.ipynb second.ipynb --write

"""


import argparse
import ast
import os
import sys
import typing

import nbformat

sys.path.insert(0, os.path.dirname(__file__))

import end_with_two_returns as gen
import nb_file_util


CODE_CELL = nbformat.notebooknode.NotebookNode


def main(argv=sys.argv) -> None:
    parser = argparse.ArgumentParser(
        description='Separate each print("..." % x) line into its own cell',
    )
    parser.add_argument('notebooks', nargs='+', help='path to an .ipynb file')
    parser.add_argument('--write', action='store_true', help='change the files; without it, only check that they can be processed')
    args = parser.parse_args(argv[1:])

    # check every path before changing any file
    missing = [path for path in args.notebooks if not os.path.isfile(path)]
    if missing:
        parser.error(f"not a file : {', '.join(missing)}")

    for path in args.notebooks:
        process_file(path, write=args.write)


def process_file(ipynb_filename:str, write:bool=False) -> None:
    new_cells = []

    for cell in gen.gen_cells(ipynb_filename):
        new_cells += process_cell(cell)

    if write:
        nb = nbformat.read(ipynb_filename, nbformat.NO_CONVERT)
        nb['cells'] = new_cells
        nb_file_util.remove_cell_id_if_not_allowed(nb)
        nbformat.write(nb, ipynb_filename)


def process_cell(cell:CODE_CELL) -> typing.List[CODE_CELL]:

    result = []

    if 'code' != cell['cell_type']:
        result.append(cell)
    else:
        new_source_list = []
        for line in cell['source'].splitlines():
            if is_line_to_separate(line) and is_safe_to_separate(line):
                new_source_list.append(separate_line(line))
                flush_source_lines(new_source_list, result)
            else:
                # Keep the line as it is: indentation is a part of the code
                new_source_list.append(line)

        flush_source_lines(new_source_list, result)

    return result


def is_line_to_separate(line:str, sep=' % ') -> bool:
    return line.startswith('print') and sep in line


def is_safe_to_separate(line:str) -> bool:
    """
    False if separating would leave code that is not one complete expression,
    for example a print() that continues on the next line
    """
    try:
        ast.parse(line)
        ast.parse(separate_line(line), mode='eval')
    except (SyntaxError, AssertionError):
        return False

    return True


def strip_parentheses(line:str) -> str:
    result = line.strip()

    if '(' == result[0]:
        result = result[1:]

    if ')' == result[-1]:
        result = result[:-1]

    return result


def separate_line(line:str) -> str:
    split = strip_parentheses(line.strip('print')).split(' % ')
    assert 2 == len(split)
    return split[-1]


def flush_source_lines(new_source_list:typing.List[str], result:typing.List[CODE_CELL]) -> None:
    # Blank lines at both ends of a cell are not necessary
    while new_source_list and not new_source_list[0].strip():
        del new_source_list[0]
    while new_source_list and not new_source_list[-1].strip():
        del new_source_list[-1]

    if new_source_list:
        result.append(get_new_code_cell(new_source_list))
    del new_source_list[:]


def get_new_code_cell(new_source_list:typing.List[str]) -> CODE_CELL:
    return nbformat.v4.new_code_cell(source='\n'.join(new_source_list))


if "__main__" == __name__:
    main(sys.argv)
