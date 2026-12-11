terraform {
  required_version = ">= 1.9.0, < 2.0.0"

  required_providers {
    cloudflare = {
      source  = "registry.terraform.io/cloudflare/cloudflare"
      version = "~> 5.30.0"
    }
  }
}

# Authentication comes from CLOUDFLARE_API_TOKEN, never a committed variable.
provider "cloudflare" {}
