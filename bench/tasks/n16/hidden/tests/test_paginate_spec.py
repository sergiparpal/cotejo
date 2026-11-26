import pytest

from catalog.pages import paginate

TEN = list(range(10))
ELEVEN = list(range(11))


def test_last_page_of_an_exact_multiple():
    last = paginate(TEN, 2, 5)
    assert last.items == [5, 6, 7, 8, 9]
    assert last.page == 2
    assert last.total_pages == 2
    assert not last.has_next
    assert last.has_prev


def test_no_page_after_the_last_one():
    with pytest.raises(ValueError):
        paginate(TEN, 3, 5)


def test_one_full_page():
    only = paginate([1, 2, 3], 1, 3)
    assert only.items == [1, 2, 3]
    assert only.total_pages == 1
    assert not only.has_next and not only.has_prev


def test_middle_page_has_both_neighbours():
    middle = paginate(ELEVEN, 2, 5)
    assert middle.items == [5, 6, 7, 8, 9]
    assert middle.total_pages == 3
    assert middle.has_next and middle.has_prev


def test_page_size_larger_than_the_list():
    only = paginate([1, 2], 1, 10)
    assert only.items == [1, 2]
    assert only.total_pages == 1
    assert not only.has_next and not only.has_prev


def test_empty_list_has_one_empty_page():
    empty = paginate([], 1, 10)
    assert empty.items == []
    assert empty.page == 1
    assert empty.total_pages == 1
    assert not empty.has_next and not empty.has_prev


def test_empty_list_has_no_second_page():
    with pytest.raises(ValueError):
        paginate([], 2, 10)


def test_page_below_one_raises():
    with pytest.raises(ValueError):
        paginate(TEN, 0, 5)
    with pytest.raises(ValueError):
        paginate(TEN, -1, 5)


def test_page_size_below_one_raises():
    for per_page in (0, -5):
        with pytest.raises(ValueError):
            paginate(TEN, 1, per_page)
        with pytest.raises(ValueError):
            paginate([], 1, per_page)
