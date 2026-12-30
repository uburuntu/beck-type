"""Command line entry point for the Beck Type collection."""
from families import collection
from toolkit.cli import main


def site_index(out):
    from families.cover import index
    from toolkit.workbench import build
    build(out, site=True)
    return index(out)


if __name__ == "__main__":
    raise SystemExit(main(collection, site_index=site_index))
