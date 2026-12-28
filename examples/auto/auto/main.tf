# Another input, from a different file.
variable "name" {}

# Not a variable.
output "name" {
  value = var.name
}
