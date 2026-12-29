"""Version 1 source contracts for the two cell-based drawing packages."""
from toolkit import compatibility
from toolkit.fonts import Fault


# Include every literal consumed by a guard, even when it isn't part of a token.
# Progress and status have finite small grammars. Sparkline probes sample
# ascending, descending, repeated and alternating points, plus the demo series.
PROBES = {
    "wayline.arrows": ("ss06", ("-->", "---->", "<-->"), "=!"),
    "signal.bars": ("ss07", tuple("[" + "#" * n + "-" * (10 - n) + "]" for n in range(11)), ""),
    "signal.sparks": ("ss08", ("[1254376589]", "[0123456789]", "[9876543210]",
                              "[0000000000]", "[9999999999]", "[0909090909]"), ""),
    "signal.status": ("ss09", ("(+)", "(-)", "(!)"), ""),
}


def select(ids):
    ids = [ids] if isinstance(ids, str) else list(ids)
    if not ids or any(key not in PROBES for key in ids):
        raise Fault("UNKNOWN_FEATURE", requested=ids, supported=list(PROBES))
    return {key: PROBES[key] for key in ids}


def inspect_font(path, weight=None):
    return compatibility.inspect_font(path, PROBES, weight)


def preflight(font, features):
    return compatibility.preflight(font, select(features))
