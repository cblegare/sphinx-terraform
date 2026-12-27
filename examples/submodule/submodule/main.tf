terraform {
  required_version = ">= 0.12"
  required_providers {
    foo = {
      source  = "https://registry.acme.com/foo"
      version = ">= 1.0"
    }
  }
}

module "foobar" {
  source = "git@github.com:module/path?ref=v7.8.9"
}

module "sub" {

}
