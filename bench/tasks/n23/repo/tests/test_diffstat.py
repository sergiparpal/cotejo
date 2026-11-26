from reviewtools.diffstat import diffstat, format_diffstat

MODIFIED = """\
diff --git a/app.py b/app.py
index 8225a12..864dd47 100644
--- a/app.py
+++ b/app.py
@@ -1,3 +1,4 @@
 import sys
-print("hello")
+print("hello, world")
+print("bye")
 sys.exit(0)
"""

BINARY = """\
diff --git a/logo.png b/logo.png
index 72d2a22..c54324a 100644
Binary files a/logo.png and b/logo.png differ
"""


def test_counts_added_and_removed_lines():
    assert diffstat(MODIFIED) == {"app.py": (2, 1)}


def test_binary_file_has_no_lines():
    assert diffstat(BINARY) == {"logo.png": (0, 0)}


def test_files_come_in_diff_order():
    assert list(diffstat(BINARY + MODIFIED)) == ["logo.png", "app.py"]


def test_format_diffstat():
    assert format_diffstat({"app.py": (2, 1), "logo.png": (0, 0)}) == (
        "app.py | +2 -1\n"
        "logo.png | +0 -0\n"
        "2 files changed, +2 -1"
    )
