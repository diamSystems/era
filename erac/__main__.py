"""Allow `python -m erac file.era`."""

import sys

from erac.cli import main

if __name__ == "__main__":
    sys.exit(main())
