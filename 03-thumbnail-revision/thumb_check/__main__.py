"""Lets `py -3 -m thumb_check` run the command line."""

import sys

from .cli import main

sys.exit(main())
