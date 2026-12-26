"""Planted bug 3: the intervals are not sorted before merging."""


def merge_intervals(intervals):
    merged = []
    for start, end in intervals:  # planted bug
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged
