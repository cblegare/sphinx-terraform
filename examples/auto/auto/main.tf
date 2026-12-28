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
