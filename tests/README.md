### Run all tests in a file:

    PYTHONPATH=. pytest tests/test_mws.py -v

### To see print output, add `-s`:

    PYTHONPATH=. pytest tests/test_mws.py -v -s

### Run a specific test in a file

    PYTHONPATH=. pytest tests/test_mws.py::test_format_a_sequential_property_list -v

### Run all tests in the tests directory

    pytest tests/ -v

### Test commands for copy-pasting

    PYTHONPATH=. pytest tests/test_mws.py -v
    PYTHONPATH=. pytest tests/test_molviz.py -v
    PYTHONPATH=. pytest tests/test_chartviz.py -v
