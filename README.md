# feynmanliang.com

A Markdown blog built with [Hugo](https://gohugo.io/) and deployed to GitHub Pages.
Hugo has a development history dating to 2013 and an
[active release history](https://github.com/gohugoio/hugo/releases).
The site uses small templates kept in this repository, without a separate theme
dependency or a runtime server.

Math is rendered **at build time** by Hugo's
[KaTeX integration](https://gohugo.io/functions/transform/tomath/), with accessible
MathML and locally hosted fonts/CSS. Reading articles and equations requires no
JavaScript or third-party CDN. The optional full-text search runs in the browser.

## Edit and preview

Requirements: Python 3.11+, Node.js 22+ (only for search tests), Make, and curl.
Hugo is pinned in [.hugo-version](.hugo-version). Its official release archives
are verified against committed SHA-256 checksums.

```sh
make bootstrap       # Install the pinned Hugo into .tools/bin; no system changes
make serve           # Live preview at http://localhost:1313, including drafts
make check           # Production build, content/link/math/feed checks, search tests
```

Alternatively, `nix develop` (or direnv) supplies the development tools; run
`make bootstrap` afterward to match CI's exact Hugo version. The VS Code
devcontainer installs the preview prerequisites and bootstraps Hugo automatically.
An existing Hugo installation can be selected with `make serve HUGO=/path/to/hugo`.
The Nix shell supports Linux and Apple Silicon macOS; Intel Macs can use Make directly.

Edit posts through Git/GitHub or any Markdown editor. The former Lume browser CMS
and Deno/sharp toolchain are no longer needed.

```sh
.tools/bin/hugo new content posts/my-post.md
```

Posts live in `content/posts/`. Keep `draft: true` until ready to publish.
Set a date and tags in the YAML front matter, and use `<!--more-->` to choose the
homepage excerpt. The URL is `/posts/<filename>/`; changing a filename changes its
URL, so add an `aliases` front matter entry when renaming a published post.
Page bundles such as `content/posts/rewrote-blog-lume/index.md` work as well.

For mathematics, write ordinary LaTeX:

```markdown
Inline: $a_i^2$ or \(a_i^2\).

$$
\sum_{i=0}^{n} a_i
$$

\[
\begin{pmatrix} a & b \\ c & d \end{pmatrix}
\]
```

Do not add Markdown escapes to underscores or double the backslashes in math.
Escape a literal currency dollar as `\$`. Code spans and fenced code blocks
keep their contents literal. Invalid LaTeX fails the build instead of publishing
a broken equation. The historical MathJax tutorial is retained;
the site's own renderer is KaTeX.

Images can be Markdown references to `/img/...` (stored in `img/`) or
images in a post's page bundle. Hugo generates responsive WebP variants for raster
images, retaining original-image fallbacks and URLs; SVGs use the original file.
Missing local images fail the build. Use descriptive alt text.

## What is preserved

- All six published posts, their dates and tags, the About page, and original images.
- Existing post URLs, `/about/`, `/archive/`, and `/archive/<tag>/`.
- RSS at `/feed.xml` and JSON Feed at `/feed.json`, with full articles, native MathML, and absolute links/images.
- Math typesetting, code highlighting, heading navigation, excerpts, and full-text search.

The migration tests build both the custom-domain site and a GitHub project site
under `/blog/`. They also exercise all four math delimiters, literal code,
draft exclusion, invalid math, missing images, internal links, and feed parity.

## Deploy

Pull requests run all checks and upload a downloadable `github-pages` build
artifact. Pushes to `master` and manual runs on `master` deploy only after the
site and infrastructure checks pass. Pull requests cannot publish the site.

The workflow reads GitHub Pages' configured base URL, so it supports the initial
`https://feynmanliang.github.io/blog/` deployment and the eventual
`https://feynmanliang.com/` domain.

Follow the [one-time Pages and domain cutover](docs/deployment.md). The Cloudflare
records and their import/plan/apply instructions are in [infra/](infra/README.md).
The workflow validates DNS code with a mocked provider; it never applies DNS or
requires a Cloudflare secret.

## Updates

Dependabot checks GitHub Actions and the Cloudflare provider monthly.
To update Hugo, change `.hugo-version` and the three official archive checksums
in `tools/hugo-checksums.txt`, run `make bootstrap && make check`, and review its
release notes. Keep the vendored KaTeX CSS/fonts aligned with Hugo's embedded
KaTeX version; [the vendor notes](static/vendor/katex/0.18.4/README.md) record their
provenance. Refresh `flake.lock` separately with `nix flake update`.
