"""Planted bug 1: touching intervals stay apart."""


def merge_intervals(intervals):
    merged = []
    for start, end in sorted(intervals):
        if merged and start < merged[-1][1]:  # planted bug
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged
