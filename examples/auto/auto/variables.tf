# The zone to deploy to.
variable "zone" {
  type = string
}

# The number of replicas.
variable "replicas" {
  default = 1
}

variable "undocumented" {}

# Internal, not worth documenting.
variable "internal" {}

# Private, hidden unless private members are shown.
variable "_private" {}
