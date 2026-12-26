"""Planted bug 2: an interval inside another shortens the merged one."""


def merge_intervals(intervals):
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = end  # planted bug
        else:
            merged.append([start, end])
    return merged
