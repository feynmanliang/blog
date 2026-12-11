data "cloudflare_zone" "site" {
  zone_id = var.cloudflare_zone_id

  lifecycle {
    postcondition {
      condition     = self.name == "feynmanliang.com"
      error_message = "Refusing to manage DNS outside the feynmanliang.com zone."
    }
  }
}

locals {
  domain = data.cloudflare_zone.site.name
  github_pages_ipv4 = toset([
    "185.199.108.153",
    "185.199.109.153",
    "185.199.110.153",
    "185.199.111.153",
  ])
  github_pages_ipv6 = toset([
    "2606:50c0:8000::153",
    "2606:50c0:8001::153",
    "2606:50c0:8002::153",
    "2606:50c0:8003::153",
  ])
}

# GitHub Pages terminates TLS and issues the certificate. Keep these DNS-only.
# https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site
resource "cloudflare_dns_record" "apex_a" {
  for_each = local.github_pages_ipv4

  zone_id = var.cloudflare_zone_id
  name    = local.domain
  type    = "A"
  content = each.value
  ttl     = 300
  proxied = false
  comment = "GitHub Pages blog; managed by feynmanliang/blog/infra"
}

resource "cloudflare_dns_record" "apex_aaaa" {
  for_each = local.github_pages_ipv6

  zone_id = var.cloudflare_zone_id
  name    = local.domain
  type    = "AAAA"
  content = each.value
  ttl     = 300
  proxied = false
  comment = "GitHub Pages blog; managed by feynmanliang/blog/infra"
}

resource "cloudflare_dns_record" "www" {
  zone_id = var.cloudflare_zone_id
  name    = "www.${local.domain}"
  type    = "CNAME"
  content = "feynmanliang.github.io"
  ttl     = 300
  proxied = false
  comment = "GitHub Pages blog; managed by feynmanliang/blog/infra"
}

resource "cloudflare_dns_record" "github_pages_verification" {
  count = var.github_pages_verification_code == null ? 0 : 1

  zone_id = var.cloudflare_zone_id
  name    = "_github-pages-challenge-feynmanliang.${local.domain}"
  type    = "TXT"
  content = var.github_pages_verification_code
  ttl     = 300
  proxied = false
  comment = "GitHub Pages domain ownership verification; retain after verification"
}
