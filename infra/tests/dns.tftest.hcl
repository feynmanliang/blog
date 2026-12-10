mock_provider "cloudflare" {
  mock_data "cloudflare_zone" {
    defaults = {
      name = "feynmanliang.com"
    }
  }
}

variables {
  cloudflare_zone_id = "00000000000000000000000000000000"
}

run "github_pages_records" {
  command = plan

  assert {
    condition = toset([for record in cloudflare_dns_record.apex_a : record.content]) == toset([
      "185.199.108.153", "185.199.109.153", "185.199.110.153", "185.199.111.153"
    ])
    error_message = "The apex must use all four GitHub Pages IPv4 addresses."
  }

  assert {
    condition = toset([for record in cloudflare_dns_record.apex_aaaa : record.content]) == toset([
      "2606:50c0:8000::153", "2606:50c0:8001::153", "2606:50c0:8002::153", "2606:50c0:8003::153"
    ])
    error_message = "The apex must use all four GitHub Pages IPv6 addresses."
  }

  assert {
    condition = alltrue([
      for record in concat(values(cloudflare_dns_record.apex_a), values(cloudflare_dns_record.apex_aaaa)) :
      record.name == "feynmanliang.com" && record.proxied == false && record.ttl == 300
    ])
    error_message = "Apex records must be DNS-only in the correct domain."
  }

  assert {
    condition = (
      cloudflare_dns_record.www.name == "www.feynmanliang.com" &&
      cloudflare_dns_record.www.type == "CNAME" &&
      cloudflare_dns_record.www.content == "feynmanliang.github.io" &&
      cloudflare_dns_record.www.proxied == false &&
      cloudflare_dns_record.www.ttl == 300
    )
    error_message = "www must be a DNS-only CNAME to the GitHub Pages hostname, without a repository path."
  }

  assert {
    condition     = length(cloudflare_dns_record.github_pages_verification) == 0
    error_message = "A verification TXT record must only be created when its public code is supplied."
  }
}

run "optional_domain_verification" {
  command = plan

  variables {
    github_pages_verification_code = "public-test-challenge"
  }

  assert {
    condition = (
      cloudflare_dns_record.github_pages_verification[0].name == "_github-pages-challenge-feynmanliang.feynmanliang.com" &&
      cloudflare_dns_record.github_pages_verification[0].type == "TXT" &&
      cloudflare_dns_record.github_pages_verification[0].content == "public-test-challenge" &&
      cloudflare_dns_record.github_pages_verification[0].proxied == false
    )
    error_message = "The public ownership challenge must use GitHub's account-specific TXT name."
  }
}

run "wrong_zone_is_rejected" {
  command = plan

  override_data {
    target = data.cloudflare_zone.site
    values = {
      name = "example.com"
    }
  }

  expect_failures = [data.cloudflare_zone.site]
}
