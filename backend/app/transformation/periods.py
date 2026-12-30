"""Signed operating periods. Only positive periods are student rounds."""

FIRST = -3


def start(records, current=None):
    first = records[0]["round"] if records else current
    return FIRST if first == FIRST else 1


def posting(t):
    return code(t) if t <= 0 else str(t)


def code(t):
    return f"H{t + 4}" if t <= 0 else f"{t:02}"
