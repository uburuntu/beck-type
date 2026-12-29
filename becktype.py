"""Command line entry point for the Beck Type collection."""
from families import COLLECTION
from toolkit.cli import main

if __name__ == "__main__":
    raise SystemExit(main(COLLECTION))
