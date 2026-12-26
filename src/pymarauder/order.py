"""Turn arrows into an order: no circles, no shortcuts, and a path to a goal. No AI here."""

from collections import defaultdict


def reachable(start, after, stop=frozenset()):
    """Everything you can get to from `start`, without walking through `stop`."""
    seen, waiting = set(), [start]
    while waiting:
        for one in after.get(waiting.pop(), ()):
            if one not in seen and one not in stop:
                seen.add(one)
                waiting.append(one)
    return seen


def without_circles(arrows):
    """`arrows` is {(first, second): strength}. The strongest arrows go in first, and an arrow
    that would close a circle is left out."""
    after, kept = defaultdict(set), {}
    for (first, second), strength in sorted(arrows.items(), key=lambda a: (-a[1], a[0])):
        if first != second and first not in reachable(second, after):
            after[first].add(second)
            kept[first, second] = strength
    return kept


def without_shortcuts(arrows):
    """If A comes before B and B before C, an arrow from A to C adds nothing to the picture."""
    after = defaultdict(set)
    for first, second in arrows:
        after[first].add(second)
    return {
        (first, second): strength
        for (first, second), strength in arrows.items()
        if not any(second in reachable(other, after) for other in after[first] - {second})
    }


def path_to(goal, arrows, place, back=None):
    """The ideas to learn, in order, ending with the goal. Give it arrows without shortcuts.

    `back` is how many steps to go back from the goal (None: all).
    Between ideas that do not need each other, the one that books introduce earlier goes first.
    """
    before = defaultdict(set)
    for first, second in arrows:
        before[second].add(first)
    needed, edge = {goal}, {goal}
    while edge and (back is None or back > 0):
        edge = {first for second in edge for first in before[second]} - needed
        needed |= edge
        back = None if back is None else back - 1
    earlier = {idea: reachable(idea, before) & needed for idea in needed}
    path = []
    while len(path) < len(needed):
        ready = [idea for idea in needed if idea not in path and earlier[idea] <= set(path)]
        path.append(min(ready, key=lambda idea: (idea == goal, place[idea], idea)))
    return path
