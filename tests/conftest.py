def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "network: needs the internet; CI skips it on a push,"
        " the monthly 'Check links' workflow runs it",
    )
