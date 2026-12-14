#!/usr/bin/env python3
import sys

from ledgerbil import ledgerbil, legacy_settings, portfolio
from ledgerbil.ledgershell import grid, investments, passthrough


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]

    command = argv[0] if argv else ""

    other = {
        "convert-settings": legacy_settings,
        "grid": grid,
        "inv": investments,
        "investments": investments,
        "pass": passthrough,
        "port": portfolio,
        "portfolio": portfolio,
    }

    if command not in other:
        return ledgerbil.main(argv)
    else:
        return other[command].main(argv[1:])


if __name__ == "__main__":
    sys.exit(main())  # pragma: no cover
