import os

path = os.path.dirname(__file__)
testdir = os.path.join(path, "files")

# a realistic journal: parsing then printing/writing it must reproduce it exactly
round_trip_file = os.path.join(testdir, "round-trip.ledger")


def read_file(filename):
    with open(filename, "r", encoding="utf-8") as f:
        return f.read()
