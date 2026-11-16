import sys

from reconx.cli.main import app
from reconx.logger import setup_logging
from reconx.version import __version__

BANNER = f"""
===================================================
                RECONX v{__version__} FINAL
         Enterprise SaaS / Security CLI & Service
===================================================
"""


def main() -> None:
    setup_logging()
    try:
        app(standalone_mode=False)
    except SystemExit as e:
        if e.code != 0:
            sys.exit(e.code)


if __name__ == "__main__":
    main()
