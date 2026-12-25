"""Backward-compatible entry point: `unified-info-fetcher config.json` == `nodefleet fetch config.json`."""
import sys

from nodefleet.cli import main as _main


def main():
    return _main(["fetch", *sys.argv[1:]])


if __name__ == "__main__":
    main()
