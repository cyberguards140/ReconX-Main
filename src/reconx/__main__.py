import logging

from reconx.config.startup_checks import run_startup_checks

logger = logging.getLogger("reconx")


def main():
    try:
        run_startup_checks()
        logger.info("Configuration loaded successfully")
    except Exception as e:
        logger.error(f"Startup failed: {e}")
        raise SystemExit(1) from e


if __name__ == "__main__":
    main()
