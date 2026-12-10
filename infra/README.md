# Cloudflare DNS for GitHub Pages

This OpenTofu configuration manages the website records for the existing
`feynmanliang.com` zone:

| Name | Type | Content |
| --- | --- | --- |
| `feynmanliang.com` | A | `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153` |
| `feynmanliang.com` | AAAA | `2606:50c0:8000::153`, `2606:50c0:8001::153`, `2606:50c0:8002::153`, `2606:50c0:8003::153` |
| `www.feynmanliang.com` | CNAME | `feynmanliang.github.io` |

Every website record uses `proxied = false` and a 300-second TTL. GitHub serves
the content and HTTPS certificate. No nameservers, mail records, Cloudflare
account settings, or other subdomains are managed. A data-source postcondition
rejects any zone whose name is not `feynmanliang.com`.

The optional GitHub ownership TXT record is described below.

## Prerequisites and validation

Use OpenTofu 1.9+; CI pins 1.13.11. The Cloudflare v5 provider is versioned and
locked in `.terraform.lock.hcl`. The configuration also uses standard Terraform
syntax. Tests use OpenTofu's mock provider and require no cloud credentials:

```sh
tofu -chdir=infra init -backend=false
make check-infra
```

For a real plan/apply, provide `CLOUDFLARE_API_TOKEN` through your secret manager
or shell environment. Scope it to **Zone → DNS → Edit** and **Zone → Zone → Read**
for **feynmanliang.com only**. Do not put the token in a tfvars file, command-line
argument, or GitHub Actions secret; the workflow does not apply infrastructure.

Set the non-secret zone ID from the Cloudflare zone overview:

```sh
export TF_VAR_cloudflare_zone_id='YOUR_32_CHARACTER_ZONE_ID'
tofu -chdir=infra init
```

Alternatively, copy `terraform.tfvars.example` to `terraform.tfvars` and replace
the zone ID. Local tfvars, plans, DNS inventories, and state files are gitignored.
Keep state backed up outside Git and use a single operator for applies. An
existing shared state backend can be configured separately if desired.

## Import existing records before changing DNS

First enable Pages, deploy the site, and save the custom domain in the repository
settings as described in [the cutover guide](../docs/deployment.md).

Export the existing DNS records from Cloudflare and record the IDs, types,
contents, TTLs, and proxy flags for the apex and `www`. Public `dig` results
show Cloudflare proxy IPs, not the private origin target or record IDs.
Retain this inventory and a state backup outside Git for rollback.

Import each existing record that corresponds to a resource below. **Only run an
import when that record exists**; missing records will be created by the plan.
The import identifier is `ZONE_ID/RECORD_ID`:

```sh
tofu -chdir=infra import \
  'cloudflare_dns_record.apex_a["185.199.108.153"]' \
  "$TF_VAR_cloudflare_zone_id/EXISTING_APEX_RECORD_ID"

tofu -chdir=infra import \
  cloudflare_dns_record.www \
  "$TF_VAR_cloudflare_zone_id/EXISTING_WWW_RECORD_ID"
```

For additional existing apex A/AAAA records, use the matching resource addresses,
for example `cloudflare_dns_record.apex_a["185.199.109.153"]` and
`cloudflare_dns_record.apex_aaaa["2606:50c0:8000::153"]`.
Never import one remote record into multiple resource addresses.

If the old apex is a **CNAME** (for example to the former Deno host), import it
into `apex_a["185.199.108.153"]`. Transition that one record before creating the
other A/AAAA records, since Cloudflare cannot have a CNAME and address records
at the same name:

```sh
tofu -chdir=infra plan \
  -target='cloudflare_dns_record.apex_a["185.199.108.153"]' \
  -out=apex-transition.tfplan
tofu -chdir=infra show apex-transition.tfplan
# After reviewing the change of this existing website record:
tofu -chdir=infra apply apex-transition.tfplan
```

This targeted apply is only for the one-time CNAME-to-A transition. Follow it
with the full plan below. If the plan proposes replacement rather than an
in-place transition, review the create/delete order before applying.

Existing records not imported into this state are **not** removed automatically.
Reconcile any extra old apex A/AAAA/CNAME records and any conflicting `www`
records during the cutover; leaving them can route visitors to the retired
origin or prevent Cloudflare from accepting the desired record type. Keep mail,
other TXT records, and unrelated hostnames intact.

## Review and apply

```sh
tofu -chdir=infra plan -out=dns.tfplan
tofu -chdir=infra show dns.tfplan
# After confirming that the plan only changes the intended website records:
tofu -chdir=infra apply dns.tfplan
tofu -chdir=infra plan -detailed-exitcode
```

The final plan should report no changes (exit 0). Verify public DNS and GitHub's
certificate using [the cutover guide](../docs/deployment.md#4-verify-dns-the-certificate-and-the-deployed-content).
No apply is automated by the repository's workflow.

## Optional domain verification

In personal GitHub account **Settings → Pages → Add a domain**, obtain the public
TXT challenge for `feynmanliang.com`. Set
`github_pages_verification_code` in your local tfvars file to that value.
It is a public verification code, not an API token.

The configuration creates:

```text
_github-pages-challenge-feynmanliang.feynmanliang.com  TXT  <public challenge>
```

If that TXT record already exists, import it:

```sh
tofu -chdir=infra import \
  'cloudflare_dns_record.github_pages_verification[0]' \
  "$TF_VAR_cloudflare_zone_id/EXISTING_VERIFICATION_RECORD_ID"
```

The ownership record can be planned/applied by itself before the website cutover
using `-target='cloudflare_dns_record.github_pages_verification[0]'`.
Verify the domain in GitHub, and keep the record and variable afterward.

References:

- [GitHub Pages DNS configuration](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site)
- [Cloudflare DNS resource and import format](https://registry.terraform.io/providers/cloudflare/cloudflare/latest/docs/resources/dns_record)
- [GitHub domain verification](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/verifying-your-custom-domain-for-github-pages)
