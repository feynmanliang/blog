output "website_dns" {
  description = "Only the website records managed by this configuration."
  value = {
    apex_a    = sort([for record in cloudflare_dns_record.apex_a : record.content])
    apex_aaaa = sort([for record in cloudflare_dns_record.apex_aaaa : record.content])
    www       = cloudflare_dns_record.www.content
    proxied   = cloudflare_dns_record.www.proxied
  }
}
