import os
import tempfile
from contextlib import contextmanager

path = os.path.dirname(__file__)
testdir = os.path.join(path, "files")

# a realistic journal: parsing then printing/writing it must reproduce it exactly
round_trip_file = os.path.join(testdir, "round-trip.ledger")

CACHE_FILE_TEST = os.path.join(testdir, ".ledgerbil_cache_test")


def read_file(filename):
    with open(filename, "r", encoding="utf-8") as f:
        return f.read()


@contextmanager
def temp_file(data):
    with tempfile.NamedTemporaryFile(mode="w", delete=False) as temp:
        temp.write(data)
    yield temp.name
    os.unlink(temp.name)


def delete_test_cache_file():
    if os.path.exists(CACHE_FILE_TEST):
        os.remove(CACHE_FILE_TEST)
