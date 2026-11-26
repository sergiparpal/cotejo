from filesync.paths import common_prefix, destination


def test_files_in_one_directory():
    assert common_prefix(["/data/a.txt", "/data/b.txt"]) == "/data"


def test_nested_directories():
    assert common_prefix(["/srv/app/src/main.py", "/srv/app/tests/test_main.py"]) == "/srv/app"


def test_relative_paths():
    assert common_prefix(["docs/guide/intro.md", "docs/guide/setup.md"]) == "docs/guide"


def test_destination():
    assert destination("/data/in/photos/a.jpg", "/data/in", "/backup") == "/backup/photos/a.jpg"


def test_names_that_share_their_first_letters():
    assert common_prefix(["/data/report.txt", "/data/reports/x.txt"]) == "/data"
