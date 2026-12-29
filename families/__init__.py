"""The trusted, ordered collection. Register a family here, outside the runner."""
from toolkit.cli import Family

COLLECTION = (
    Family("pairwise", "Beck Pairwise", "families.pairwise", "examples/reader.json", ""),
    Family("wayline", "Beck Wayline", "families.wayline", "examples/wayline.json", "wayline"),
)
