from timekeeper.durations import parse_duration


def accepted(texts):
    """The texts that parse_duration does not reject with ValueError."""
    result = []
    for text in texts:
        try:
            parse_duration(text)
        except ValueError:
            continue
        result.append(text)
    return result


def test_hours_and_minutes():
    assert parse_duration("1h30m") == 5400


def test_minutes_and_seconds():
    assert parse_duration("2m5s") == 125


def test_hours_and_seconds_without_minutes():
    assert parse_duration("1h5s") == 3605


def test_all_three_units():
    assert parse_duration("1h2m3s") == 3723


def test_a_single_unit_still_works():
    assert parse_duration("90s") == 90
    assert parse_duration("5m") == 300
    assert parse_duration("2h") == 7200


def test_one_space_between_parts():
    assert parse_duration("1h 30m") == 5400
    assert parse_duration("2m 5s") == 125
    assert parse_duration("1h 2m 3s") == 3723


def test_other_spaces_are_rejected():
    assert accepted(["1h  30m", " 1h", "1h ", "1 h", "1h 30 m", "1h  5s", " 5m", "1h\t30m"]) == []


def test_units_out_of_order_are_rejected():
    assert accepted(["30m1h", "5s2m", "1h3s2m"]) == []


def test_a_repeated_unit_is_rejected():
    assert accepted(["1h1h", "1m 1m", "1h2m3s4s"]) == []


def test_an_empty_string_is_rejected():
    assert accepted([""]) == []


def test_unknown_units_are_rejected():
    assert accepted(["3d", "1h30x", "2w"]) == []


def test_a_part_without_number_or_unit_is_rejected():
    assert accepted(["h", "1h30", "m5s", "1h m"]) == []
