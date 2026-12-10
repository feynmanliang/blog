#!/usr/bin/env python3
"""Exercise rendering behaviors that can regress during a generator migration."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

from check_site import Document, check_site

ROOT = Path(__file__).resolve().parents[1]
PROJECT_URL = "https://feynmanliang.github.io/blog/"

FIXTURE = r"""---
title: Rendering regression fixture
date: 2020-01-01
tags: [test]
---

Inline dollar math $x_i$ and inline parenthesis math \(y^2\).

$$
\sum_{i=0}^{n} x_i
$$

\[
\begin{pmatrix} a & b \\ c & d \end{pmatrix}
\]

An inline code example: `$literal$`.

~~~tex
$not_math$
\(also_not_math\)
~~~

An escaped currency amount: \$5.

## Linked heading

[A post](/posts/hilbert-basis-theorem/) and [this heading](#linked-heading).

[An external query](https://example.com/?a=1&b=2 'A "quoted" title').

[A network-relative link](//example.com/thing).

![An "image"](/img/flux-k8s-yaml-ls/autocomplete.png 'A "quoted" image')

![A vector diagram](/img/rendering-fixture.svg)

![A bundle image](diagram.png)

![An external image](//example.com/image.png)
"""


def main(hugo):
    executable = shutil.which(hugo) or str(Path(hugo).resolve())
    with tempfile.TemporaryDirectory(prefix="blog-rendering-") as temporary:
        temporary = Path(temporary)
        for directory in ("assets", "content", "img", "layouts", "static"):
            shutil.copytree(ROOT / directory, temporary / directory)
        shutil.copyfile(ROOT / "hugo.toml", temporary / "hugo.toml")
        posts = temporary / "content/posts"
        bundle = posts / "rendering-fixture"
        bundle.mkdir()
        fixture = bundle / "index.md"
        fixture.write_text(FIXTURE)
        shutil.copyfile(
            ROOT / "img/flux-k8s-yaml-ls/autocomplete.png", bundle / "diagram.png"
        )
        (temporary / "img/rendering-fixture.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="10">'
            '<rect width="20" height="10" fill="blue"/></svg>'
        )
        (posts / "draft-fixture.md").write_text(
            "---\ntitle: Unpublished draft fixture\ndate: 2020-01-01\ndraft: true\n---\nPrivate draft.\n"
        )

        command = [
            executable, "--source", str(temporary), "--baseURL", PROJECT_URL,
            "--minify", "--panicOnWarning", "--printPathWarnings",
            "--cacheDir", str(temporary / "cache"),
        ]
        built = subprocess.run(command, text=True, capture_output=True)
        if built.returncode:
            raise AssertionError(built.stdout + built.stderr)
        public = temporary / "public"
        document = Document((public / "posts/rendering-fixture/index.html").read_text())
        assert document.math == 4, "All four supported math delimiters must render"
        code = "".join(document.code)
        assert "$literal$" in code, "Inline code must preserve math delimiters"
        assert "$not_math$" in code and r"\(also_not_math\)" in code, "Fenced code must stay literal"
        assert not (public / "posts/draft-fixture").exists(), "Drafts must not be published"
        assert "Unpublished draft fixture" not in (public / "search-index.json").read_text()
        check_site(public, PROJECT_URL)
        json_items = json.loads((public / "feed.json").read_text())["items"]
        json_content = next(
            item["content_html"] for item in json_items if item["url"].endswith("/rendering-fixture/")
        )
        rss_items = ET.parse(public / "feed.xml").findall("channel/item")
        rss_content = next(
            item.findtext("description") for item in rss_items
            if item.findtext("link").endswith("/rendering-fixture/")
        )
        for content in (json_content, rss_content):
            feed_document = Document(content)
            link = next(anchor for anchor in feed_document.anchors if "a=1" in anchor["href"])
            assert link["href"] == "https://example.com/?a=1&b=2"
            assert link["title"] == 'A "quoted" title', "Feed link titles must be HTML-escaped"
            assert feed_document.images[0]["alt"] == document.images[0]["alt"]
            assert feed_document.images[0]["title"] == 'A "quoted" image'
            assert feed_document.images[1]["src"] == PROJECT_URL + "img/rendering-fixture.svg"
            assert feed_document.images[2]["src"] == PROJECT_URL + "posts/rendering-fixture/diagram.png"
            assert feed_document.images[3]["src"] == "https://example.com/image.png"

        fixture.write_text(FIXTURE + "\nInvalid math: $\\notARealLaTeXCommand{x}$\n")
        invalid = subprocess.run(command, text=True, capture_output=True)
        assert invalid.returncode != 0, "Invalid LaTeX must fail the build"
        assert "notARealLaTeXCommand" in invalid.stdout + invalid.stderr

        fixture.write_text(FIXTURE + "\n![Missing image](/img/does-not-exist.png)\n")
        missing = subprocess.run(command, text=True, capture_output=True)
        assert missing.returncode != 0, "A missing local image must fail the build"
        assert "does-not-exist.png" in missing.stdout + missing.stderr
    print("Checked math delimiters, literal code, drafts, project-site paths, and rendering failures")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hugo", default="hugo")
    main(parser.parse_args().hugo)
