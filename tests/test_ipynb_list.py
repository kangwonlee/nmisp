import os
import pathlib
import sys

import pytest

file_path = pathlib.Path(__file__).absolute()
test_folder_path = file_path.parent.absolute()

sys.path.insert(0, str(test_folder_path))

import ipynb_list


@pytest.fixture
def ignore_true() -> pathlib.Path:
    return pathlib.Path('~/Documents/Python Scripts/proj/subfolder/.ipynb_checkpoints')


@pytest.fixture
def ignore_true_in_env2() -> pathlib.Path:
    return pathlib.Path('~/Documents/Python Scripts/proj/subfolder/')


@pytest.fixture
def ignore_false_in_env2() -> pathlib.Path:
    return pathlib.Path('~/Documents/Python Scripts/proj/')


@pytest.fixture
def env_ignore_folder_2(monkeypatch) -> None:
    # monkeypatch puts back the value from before the test; CI sets one
    monkeypatch.setenv('TEST_IPYNB_IGNORE_FOLDER', os.pathsep.join(['subfolder', 'temp']))


def test_is_ignore_env_ignore_folder(env_ignore_folder_2, ignore_true, ignore_true_in_env2, ignore_false_in_env2):
    assert ipynb_list.is_ignore(ignore_true)

    assert ipynb_list.is_ignore(ignore_true_in_env2)

    assert not ipynb_list.is_ignore(ignore_false_in_env2)


def test_get_filename_tuple(env_ignore_folder_2):

    tuple_under_test = ipynb_list.get_filename_tuple()

    assert tuple_under_test, "List empty"

    for filename in tuple_under_test:
        assert isinstance(filename, str)
        assert os.path.exists(filename), f"File Not Found {filename}"
        # from the starting folder, because its own path may have an ignored name
        relative_path = pathlib.Path(filename).relative_to(pathlib.Path().absolute())
        assert not ipynb_list.is_ignore(relative_path), f"Unexpected file {filename}"


def test_get_ignore_list():
    assert all(ipynb_list.get_ignore_set())


def test_is_ignore__true(ignore_true):
    assert ipynb_list.is_ignore(ignore_true)


def test_is_ignore__false(ignore_true_in_env2):
    assert not ipynb_list.is_ignore(ignore_true_in_env2)


def test_get_filename_tuple__env_input(env_ignore_folder_2):
    list_under_test = ipynb_list.get_filename_tuple(
        os.path.abspath(
            os.environ.get('TEST_IPYNB_FOLDER', '')
        )
    )

    assert list_under_test, "List empty"

    for filename in ipynb_list.get_filename_tuple(os.path.abspath(
                os.environ.get('TEST_IPYNB_FOLDER', '')
            )):
        assert isinstance(filename, str)
        assert os.path.exists(filename), f"File Not Found {filename}"
        # from the starting folder, because its own path may have an ignored name
        relative_path = pathlib.Path(filename).relative_to(
            os.path.abspath(os.environ.get('TEST_IPYNB_FOLDER', ''))
        )
        assert not ipynb_list.is_ignore(relative_path), f"Unexpected file {filename}"
