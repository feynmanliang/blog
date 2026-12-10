variable "cloudflare_zone_id" {
  description = "Existing Cloudflare zone ID for feynmanliang.com."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[0-9a-f]{32}$", var.cloudflare_zone_id))
    error_message = "Use the 32-character Cloudflare zone ID for feynmanliang.com."
  }
}

variable "github_pages_verification_code" {
  description = "Optional public TXT challenge from GitHub account Settings > Pages. This is not an API token."
  type        = string
  default     = null

  validation {
    condition     = var.github_pages_verification_code == null ? true : length(trimspace(var.github_pages_verification_code)) > 0
    error_message = "Provide the public GitHub verification code, or leave it null."
  }
}
