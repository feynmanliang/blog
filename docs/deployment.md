# GitHub Pages and custom-domain cutover

The source repository is **feynmanliang/blog**. Its Pages project URL is
`https://feynmanliang.github.io/blog/`; the final canonical URL is
`https://feynmanliang.com/`.

The separate `feynmanliang/feynmanliang.github.io` repository contains the older
site. Nothing in this migration changes that repository.

## 1. Enable Pages and deploy the merged source

Before merging, open [blog Settings → Pages](https://github.com/feynmanliang/blog/settings/pages)
and choose **GitHub Actions** as the publishing source. The `github-pages`
environment should permit deployments from `master`.

For the equivalent CLI setup, use an account with repository administration access:

```sh
gh api --method POST repos/feynmanliang/blog/pages -f build_type=workflow
```

If Pages already exists, use `--method PUT` instead of `POST`.
This is a one-time repository setting, not a secret required by the workflow.

Merge the migration PR after its checks pass. The `Blog` workflow builds, checks,
and deploys the site on `master`. To retry or redeploy:

```sh
gh workflow run deploy.yml --repo feynmanliang/blog --ref master
gh run list --repo feynmanliang/blog --workflow deploy.yml --limit 5
```

Wait for the **Deploy GitHub Pages** job to succeed. Check the homepage, a math
post, and search at the project URL before changing DNS. The workflow uses
`actions/configure-pages` to build assets and links with the correct `/blog/`
prefix at this stage.

## 2. Attach the domain to this repository

In personal account **Settings → Pages**, add and verify `feynmanliang.com`
if it is not already verified. The optional verification TXT record is supported
by [the Cloudflare configuration](../infra/README.md#optional-domain-verification).
Keep the TXT record after verification.

In **blog Settings → Pages → Custom domain**, save `feynmanliang.com`.
Do this **before** pointing DNS at GitHub. The CLI equivalent is:

```sh
gh api --method PUT repos/feynmanliang/blog/pages -f cname=feynmanliang.com
gh api repos/feynmanliang/blog/pages \
  --jq '{build_type, cname, html_url, https_enforced}'
```

Expected: `build_type: "workflow"` and `cname: "feynmanliang.com"`.
If GitHub reports that the domain belongs to another repository, resolve that
association first; a DNS change cannot fix a conflicting Pages custom-domain
setting.

Custom Actions deployments do **not** configure the domain from a `CNAME` file.
The Pages setting/API above is required.

Run the workflow again on `master` after saving the domain. This rebuilds
canonical URLs, feeds, and assets for `https://feynmanliang.com/`.
After the association changes, GitHub may redirect the project URL to the custom
domain before DNS has been switched.

## 3. Import, plan, and apply the website DNS

Follow [infra/README.md](../infra/README.md). Import existing website records
before applying, account for any old apex CNAME, and inspect the saved plan.
Only apex/`www` website records and the optional ownership TXT record are in scope.

The desired records are the four GitHub Pages A records, four AAAA records, and a
`www` CNAME to `feynmanliang.github.io`. All are **DNS only** (`proxied = false`).
GitHub terminates HTTPS; Cloudflare is the authoritative DNS provider.

## 4. Verify DNS, the certificate, and the deployed content

```sh
dig +short feynmanliang.com A
dig +short feynmanliang.com AAAA
dig +short www.feynmanliang.com CNAME
gh api repos/feynmanliang/blog/pages \
  --jq '{status, cname, html_url, https_enforced, https_certificate}'
```

Compare the DNS answers with `tofu -chdir=infra output website_dns`.
Allow DNS caches and GitHub's certificate provisioning to finish. When Pages
offers **Enforce HTTPS**, enable it (or run the following):

```sh
gh api --method PUT repos/feynmanliang/blog/pages -F https_enforced=true
curl --fail --head https://feynmanliang.com/
curl --fail --head https://feynmanliang.com/posts/hilbert-basis-theorem/
curl --fail --head https://feynmanliang.com/feed.xml
curl --fail --head https://www.feynmanliang.com/
```

Confirm that the apex serves the new site, `www` redirects to the apex, and the
browser displays math and images without certificate errors. A successful Actions
run alone does not prove the custom domain is working. If certificate issuance
stalls, check Pages' DNS diagnostic and any existing CAA records using
[GitHub's HTTPS troubleshooting guide](https://docs.github.com/en/pages/getting-started-with-github-pages/securing-your-github-pages-site-with-https).

## Rollback

For a content or template regression, revert the offending commit on `master`;
the same workflow redeploys it. Keep the Pages source set to GitHub Actions.

Before DNS changes, retain the exported website record values and a state backup.
To reverse a DNS cutover, restore those specific record values and proxy settings
after reviewing a new plan. Restoring a record that points to a retired hosting
service will not restore a working site. Do not remove the GitHub domain
association while public DNS still points to GitHub Pages.

References:

- [Hugo's GitHub Pages deployment guide](https://gohugo.io/host-and-deploy/deploy-to-github-pages/)
- [GitHub custom-domain configuration and DNS addresses](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site)
- [GitHub Pages REST API](https://docs.github.com/en/rest/pages/pages)
