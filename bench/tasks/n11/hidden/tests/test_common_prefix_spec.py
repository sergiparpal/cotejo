from filesync.paths import common_prefix


def test_whole_components_only():
    assert common_prefix(["/home/ann/notes.txt", "/home/anna/notes.txt"]) == "/home"


def test_one_path_is_the_parent_of_the_other():
    assert common_prefix(["/data", "/data/reports/x.txt"]) == "/data"


def test_identical_paths():
    assert common_prefix(["/srv/app/main.py", "/srv/app/main.py"]) == "/srv/app/main.py"


def test_three_paths():
    paths = ["/srv/www/a/index.html", "/srv/www/b/index.html", "/srv/www/a/style.css"]
    assert common_prefix(paths) == "/srv/www"


def test_trailing_slashes_are_ignored():
    assert common_prefix(["/data/logs/", "/data/logs/today.txt"]) == "/data/logs"
    assert common_prefix(["/data/logs/", "/data/logs"]) == "/data/logs"
    assert common_prefix(["/data/logs/", "/data/logs/"]) == "/data/logs"


def test_single_path_comes_back_without_trailing_slash():
    assert common_prefix(["/data/logs/"]) == "/data/logs"
    assert common_prefix(["/data/report.txt"]) == "/data/report.txt"
    assert common_prefix(["docs/"]) == "docs"


def test_only_the_root_is_shared():
    assert common_prefix(["/etc/hosts", "/var/log/syslog"]) == "/"
    assert common_prefix(["/etc/", "/var/"]) == "/"


def test_relative_paths_with_nothing_in_common():
    assert common_prefix(["src/app.py", "srv/app.py"]) == ""
    assert common_prefix(["src/a.py", "docs/b.md"]) == ""


def test_relative_paths_by_components():
    assert common_prefix(["src/app/main.py", "src/app/util.py"]) == "src/app"
    assert common_prefix(["src/app/", "src/application/main.py"]) == "src"


def test_empty_list():
    assert common_prefix([]) == ""
