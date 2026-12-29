# Another input, from a different file.
variable "name" {}

# The same name as the variable, but a different thing.
output "name" {
  value = var.name
}

# Where to find it.
output "url" {
  value = "https://example.com"
}

# The identifier of the thing.
output "id" {
  value = 1
}

output "undocumented" {
  value = 2
}

# The web server.
resource "foo_server" "web" {}

# The API server.
resource "foo_server" "api" {
  name = "api"
}

resource "foo_disk" "plain" {}

# The latest image.
data "foo_image" "latest" {}

data "foo_image" "stable" {}

# Is the service healthy?
check "health" {
  # Nested blocks are not top level.
  data "foo_inner" "nested" {}

  assert {
    condition     = true
    error_message = "Unhealthy."
  }
}

check "unchecked" {}

# Deploy the service.
action "foo_invoke" "deploy" {}

action "foo_invoke" "unnamed" {}
