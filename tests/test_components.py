"""The map clean-up step: tools/components.py."""

from tools.components import StrongComponentFinder

from .conftest import make_graph


def test_largest_component_drops_one_way_traps():
    # 1 <-> 2 <-> 3 is a normal two-way street; 3 -> 4 is one-way into a dead end (4 can never leave).
    points = {
        1: (41.30, 69.20),
        2: (41.30, 69.21),
        3: (41.30, 69.22),
        4: (41.30, 69.23),
    }
    graph = make_graph(points, [(1, 2, False), (2, 3, False), (3, 4, True)])

    assert StrongComponentFinder(graph).largest_component() == {1, 2, 3}
