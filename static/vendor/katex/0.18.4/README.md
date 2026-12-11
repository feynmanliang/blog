# KaTeX 0.18.4 styles and fonts

These unmodified files come from the official
[KaTeX npm release](https://registry.npmjs.org/katex/-/katex-0.18.4.tgz):
`dist/katex.min.css`, `dist/fonts/`, and `LICENSE`.

The release tarball's npm SHA-512 integrity value is:

```text
sha512-IMPntbRLOU+eu88XDiFKqQ8Akhr9Tv7jDMXqPhjG9SI1JMA4DIgXk4x9k4skJz2NZJXBRbC+2pYBLj9olqcZow==
```

Hugo 0.172.0 embeds the math renderer; the browser only needs its matching CSS and
fonts. No KaTeX JavaScript is included. The MIT license is retained in `LICENSE`.

When upgrading Hugo's embedded KaTeX, obtain the matching official package with
`npm pack --ignore-scripts katex@VERSION`, verify its published integrity value,
copy these three paths into a new versioned directory, and update
`params.katexVersion` in `hugo.toml`. Check rendered inline/display equations and
the mobile layout, in addition to `make check`.
