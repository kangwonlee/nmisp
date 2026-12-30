import pathlib
import sys

# so that each test file can import the modules in utils, also when it runs alone
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent.absolute()))
