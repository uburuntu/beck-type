"""Fit the Wayline arrow alphabet to Inconsolata's 500-unit operators."""
from functools import partial

from families import wayline
from families.cover import IDENTITY
from families.wayline import arrows
from toolkit.static import StaticFamily


# Align the shaft with the center of the equal sign (316). The thickness
# follows the hyphen in each weight. Give the narrower head a shorter wing.
DESIGN = arrows.Design(
    cell=500, axis=316, overlap=18,
    regular=arrows.ArrowHead(34, 82, 307, (122, 518), (167, 564), 438),
    bold=arrows.ArrowHead(48, 73, 262, (103, 504), (170, 573), 450),
)


def verify(font, result, style, source):
    return wayline.verify_arrows(
        font, result, style, source, design=DESIGN, catalog=project.catalog, neighbors="ÑÁ",
        upstream={"ss01": "*~^", "ss02": "0", "ss03": "\"'", "zero": "0", "dlig": "-> <- =>"},
    )


project = StaticFamily(
    __file__, parts=IDENTITY, ink="orange", source="inconsolata", template=wayline.project.template,
    install=partial(wayline.install, design=DESIGN), verify=verify,
    probes=wayline.CONNECTIONS,
    description="Based on Inconsolata 3.001. Enable ss06 for arrows and ss10 for labels. Leave dlig off.",
    feature={**wayline.features(DESIGN), "conflicts": ["dlig"]},
)
schema, inspect, plan = project.schema, project.inspect, project.plan
build, matrix = project.build, project.matrix
