#!/usr/bin/env python3
"""Check the generated site's migration contract, links, assets, and feeds."""

import argparse
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET

LEGACY_POSTS = {
    "mathjax-integration",
    "hilbert-basis-theorem",
    "noetherian-modules-and-ses-for-quotients",
    "prime-maximal-ideals",
    "rewrote-blog-lume",
    "flux-k8s-yaml-ls",
}


class Document(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.anchors = []
        self.images = []
        self.ids = []
        self.canonical = []
        self.math = 0
        self.math_errors = 0
        self.inline_scripts = 0
        self.code = []
        self._code_depth = 0
        self.feed(source)

    def handle_starttag(self, tag, attributes):
        attributes = dict(attributes)
        if tag == "a":
            self.anchors.append(attributes)
        if tag == "img":
            self.images.append(attributes)
        if "id" in attributes:
            self.ids.append(attributes["id"])
        for name in ("href", "src"):
            if attributes.get(name):
                self.links.append(attributes[name])
        for candidate in attributes.get("srcset", "").split(","):
            if candidate.strip():
                self.links.append(candidate.strip().split()[0])
        if tag == "link" and attributes.get("rel") == "canonical":
            self.canonical.append(attributes["href"])
        self.math += tag == "math"
        self.math_errors += "katex-error" in attributes.get("class", "").split()
        self.inline_scripts += tag == "script" and not attributes.get("src")
        if tag == "code":
            self._code_depth += 1

    def handle_endtag(self, tag):
        if tag == "code":
            self._code_depth -= 1

    def handle_data(self, data):
        if self._code_depth:
            self.code.append(data)


def check_site(directory, base_url):
    directory = Path(directory).resolve()
    base_url = base_url.rstrip("/") + "/"
    base = urlsplit(base_url)
    documents = {
        path: Document(path.read_text()) for path in directory.rglob("*.html")
    }
    errors = []

    def require(condition, message):
        if not condition:
            errors.append(message)

    def public_url(path):
        relative = path.relative_to(directory).as_posix()
        if relative.endswith("index.html"):
            relative = relative[:-len("index.html")]
        return urljoin(base_url, relative)

    def check_link(link, source):
        target = urlsplit(urljoin(public_url(source), link))
        if target.scheme not in ("http", "https") or target.netloc != base.netloc:
            return
        if not target.path.startswith(base.path):
            errors.append(f"{source.relative_to(directory)}: link escapes site base: {link}")
            return
        relative = unquote(target.path[len(base.path):])
        resolved = directory / relative
        if resolved.is_dir():
            resolved /= "index.html"
        require(resolved.is_file(), f"{source.relative_to(directory)}: missing target {link}")
        if target.fragment and resolved in documents:
            require(
                unquote(target.fragment) in documents[resolved].ids,
                f"{source.relative_to(directory)}: missing anchor {link}",
            )

    for path, document in documents.items():
        relative = path.relative_to(directory)
        require(
            document.canonical == [public_url(path)],
            f"{relative}: incorrect canonical URL {document.canonical}",
        )
        require(document.math_errors == 0, f"{relative}: KaTeX error markup")
        require(document.inline_scripts == 0, f"{relative}: unexpected inline script")
        duplicates = [name for name, count in Counter(document.ids).items() if count > 1]
        require(not duplicates, f"{relative}: duplicate IDs {duplicates}")
        for link in document.links:
            check_link(link, path)
        if document.math:
            require(
                any("/vendor/katex/" in link and link.endswith(".css") for link in document.links),
                f"{relative}: rendered math has no local KaTeX stylesheet",
            )
        require(
            "transform-images" not in path.read_text(),
            f"{relative}: unprocessed Lume image directive",
        )

    for relative in (
        "index.html", "about/index.html", "archive/index.html", "search/index.html",
        "404.html", "feed.xml", "feed.json", "search-index.json", "sitemap.xml", "robots.txt",
        "archive/math/index.html", "archive/algebraic-geometry/index.html",
        *(f"posts/{slug}/index.html" for slug in LEGACY_POSTS),
    ):
        require((directory / relative).is_file(), f"Missing preserved URL: {relative}")

    # A migration regression must not silently turn mathematical posts into plain text.
    for slug, minimum in {
        "mathjax-integration": 2,
        "hilbert-basis-theorem": 120,
        "noetherian-modules-and-ses-for-quotients": 60,
        "prime-maximal-ideals": 110,
        "rewrote-blog-lume": 2,
    }.items():
        path = directory / f"posts/{slug}/index.html"
        if path in documents:
            require(documents[path].math >= minimum, f"{slug}: missing rendered mathematics")

    # Verify local CSS font/image URLs too; this catches missing vendored KaTeX fonts.
    for path in directory.rglob("*.css"):
        for match in re.finditer(r"url\(([^)]+)\)", path.read_text()):
            target = match.group(1).strip("'\" ")
            if not urlsplit(target).scheme:
                resolved = (path.parent / unquote(target.split("#", 1)[0])).resolve()
                require(resolved.is_file(), f"{path.relative_to(directory)}: missing asset {target}")

    index = json.loads((directory / "search-index.json").read_text())
    index_urls = {urljoin(base_url, post["url"]) for post in index}
    expected_urls = {urljoin(base_url, f"posts/{slug}/") for slug in LEGACY_POSTS}
    require(expected_urls <= index_urls, "Search index is missing migrated posts")
    require(len(index_urls) == len(index), "Duplicate search results")
    for post in index:
        require(bool(post["title"] and post["content"]), f"Empty search entry: {post['url']}")
        check_link(post["url"], directory / "index.html")

    feed = json.loads((directory / "feed.json").read_text())
    require(feed["version"] == "https://jsonfeed.org/version/1.1", "Unexpected JSON Feed version")
    require(feed["home_page_url"] == base_url, "JSON Feed has an incorrect home URL")
    require({item["url"] for item in feed["items"]} == index_urls, "JSON Feed/search post mismatch")
    require(
        all(item.get("content_html") and item.get("date_published") for item in feed["items"]),
        "JSON Feed lost post content or dates",
    )

    def check_feed_content(url, content):
        document = Document(content)
        page_path = directory / unquote(urlsplit(url).path[len(base.path):]) / "index.html"
        require("katex-html" not in content, f"Feed {url}: math requires website-only CSS")
        require(document.inline_scripts == 0, f"Feed {url}: unexpected inline script")
        if page_path in documents:
            require(document.math == documents[page_path].math, f"Feed {url}: missing equations")
        for link in document.links:
            require(bool(urlsplit(link).scheme), f"Feed {url}: relative link or image: {link}")
            check_link(link, page_path)

    for item in feed["items"]:
        check_feed_content(item["url"], item["content_html"])

    rss = ET.parse(directory / "feed.xml")
    require(
        {item.findtext("link") for item in rss.findall("channel/item")} == index_urls,
        "RSS/search post mismatch",
    )
    for item in rss.findall("channel/item"):
        check_feed_content(item.findtext("link"), item.findtext("description") or "")
    ET.parse(directory / "sitemap.xml")
    require(
        f"Sitemap: {base_url}sitemap.xml" in (directory / "robots.txt").read_text(),
        "robots.txt points at the wrong sitemap",
    )

    if errors:
        raise AssertionError("\n".join(errors))
    math_count = sum(
        document.math for path, document in documents.items()
        if path.relative_to(directory).parts[0] == "posts"
    )
    print(f"Checked {len(documents)} HTML pages, {len(index)} posts, {math_count} equations, links, assets, and feeds at {base_url}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--base-url", default="https://feynmanliang.com/")
    arguments = parser.parse_args()
    check_site(arguments.directory, arguments.base_url)
