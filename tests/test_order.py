from pymarauder.order import path_to, reachable, without_circles, without_shortcuts


def test_the_weakest_arrow_of_a_circle_is_dropped():
    arrows = {(1, 2): 0.9, (2, 3): 0.8, (3, 1): 0.7}
    assert without_circles(arrows) == {(1, 2): 0.9, (2, 3): 0.8}


def test_two_opposite_arrows_keep_the_stronger_one():
    assert without_circles({(1, 2): 0.6, (2, 1): 0.9}) == {(2, 1): 0.9}


def test_shortcuts_are_not_drawn():
    arrows = {(1, 2): 0.9, (2, 3): 0.9, (1, 3): 0.9, (1, 4): 0.9}
    assert set(without_shortcuts(arrows)) == {(1, 2), (2, 3), (1, 4)}


def test_a_path_has_everything_needed_in_order():
    arrows = {(1, 2): 1, (2, 4): 1, (3, 4): 1, (4, 5): 1}
    place = {1: 0.5, 2: 0.6, 3: 0.1, 4: 0.7, 5: 0.0}
    assert path_to(4, arrows, place) == [3, 1, 2, 4]  # 5 comes later, so it is not here


def test_a_path_can_start_a_few_steps_back():
    arrows = {(1, 2): 1, (2, 3): 1, (3, 4): 1}
    place = dict.fromkeys(range(5), 0)
    assert path_to(4, arrows, place, back=1) == [3, 4]
    assert path_to(4, arrows, place, back=2) == [2, 3, 4]


def test_reachable_does_not_walk_through_a_stop():
    assert reachable(1, {1: {2}, 2: {3}}, stop={2}) == set()


def test_the_order_holds_when_the_link_between_is_left_out():
    arrows = {(1, 2): 1, (2, 3): 1, (3, 4): 1, (1, 4): 1}  # 1 and 3 are one step back, 2 is not
    place = {1: 0.9, 2: 0.5, 3: 0.1, 4: 1}
    assert path_to(4, arrows, place, back=1) == [1, 3, 4]
