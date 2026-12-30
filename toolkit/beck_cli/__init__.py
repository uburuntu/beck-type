"""The installable CLI has no dependency on the sample collection."""

VERSION = "0.8.0"


def main():
    from .cli import main
    return main()
