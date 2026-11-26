"""Slugs and paths of the blog's posts."""

from datetime import date


def slugify(title: str) -> str:
    """Turn a post title into the slug of its URL, such as "my-first-post"."""
    return title.lower().replace(" ", "-")


def post_path(published: date, title: str) -> str:
    """The URL path of a post, such as "/2026/03/my-first-post/"."""
    return f"/{published:%Y/%m}/{slugify(title)}/"


def unique_slug(title: str, taken: set[str]) -> str:
    """A slug for title that no other post uses yet: "my-post", then "my-post-2", "my-post-3"..."""
    slug = slugify(title)
    candidate, number = slug, 2
    while candidate in taken:
        candidate = f"{slug}-{number}"
        number += 1
    return candidate
