from reviewtools.diffstat import diffstat

TWO_HUNKS = """\
diff --git a/shapes.py b/shapes.py
index cf220ea..f2b5075 100644
--- a/shapes.py
+++ b/shapes.py
@@ -1,3 +1,6 @@
+import math
+
+
 def area(w, h):
     return w * h
 
@@ -7,4 +10,4 @@ def perimeter(w, h):
 
 
 def diagonal(w, h):
-    return (w * w + h * h) ** 0.5
+    return math.hypot(w, h)
"""

NEW_FILE = """\
diff --git a/docs/CHANGELOG.md b/docs/CHANGELOG.md
new file mode 100644
index 0000000..d8bf547
--- /dev/null
+++ b/docs/CHANGELOG.md
@@ -0,0 +1,3 @@
+# Changelog
+
+- First release.
"""

DELETED = """\
diff --git a/old_settings.py b/old_settings.py
deleted file mode 100644
index adac0dd..0000000
--- a/old_settings.py
+++ /dev/null
@@ -1,3 +0,0 @@
-import os
-
-TOKEN = os.environ["TOKEN"]
"""

NO_NEWLINE = """\
diff --git a/VERSION.txt b/VERSION.txt
index 6fb6ae0..f9244e2 100644
--- a/VERSION.txt
+++ b/VERSION.txt
@@ -1,2 +1,2 @@
 name = "demo"
-version = "1"
\\ No newline at end of file
+version = "2"
\\ No newline at end of file
"""

SQL = """\
diff --git a/users.sql b/users.sql
index 981bcd9..f7782ae 100644
--- a/users.sql
+++ b/users.sql
@@ -1,4 +1,4 @@
 SELECT id, name
--- legacy filter, see #12
 FROM users
-WHERE active = 1;
+WHERE active = 1
+  AND deleted_at IS NULL;
"""

FRONT_MATTER = """\
diff --git a/notes.md b/notes.md
index 6d9aef5..54fa649 100644
--- a/notes.md
+++ b/notes.md
@@ -1,6 +1,2 @@
----
-title: Notes
----
-
 Some text.
 More text.
"""

BINARY = """\
diff --git a/logo.png b/logo.png
index 72d2a22..c54324a 100644
Binary files a/logo.png and b/logo.png differ
"""


def test_header_lines_are_not_counted_in_a_file_with_two_hunks():
    assert diffstat(TWO_HUNKS) == {"shapes.py": (4, 1)}


def test_new_file_is_named_after_its_new_path():
    assert diffstat(NEW_FILE) == {"docs/CHANGELOG.md": (3, 0)}


def test_deleted_file_is_named_after_its_old_path():
    assert diffstat(DELETED) == {"old_settings.py": (0, 3)}


def test_no_newline_marker_is_not_counted():
    assert diffstat(NO_NEWLINE) == {"VERSION.txt": (1, 1)}


def test_removed_sql_comment_counts_as_a_removed_line():
    assert diffstat(SQL) == {"users.sql": (2, 2)}


def test_removed_lines_of_dashes_count():
    assert diffstat(FRONT_MATTER) == {"notes.md": (0, 4)}


def test_several_files_in_one_diff():
    diff = TWO_HUNKS + BINARY + DELETED + NEW_FILE + SQL + NO_NEWLINE
    assert diffstat(diff) == {
        "shapes.py": (4, 1),
        "logo.png": (0, 0),
        "old_settings.py": (0, 3),
        "docs/CHANGELOG.md": (3, 0),
        "users.sql": (2, 2),
        "VERSION.txt": (1, 1),
    }


def test_empty_diff():
    assert diffstat("") == {}
