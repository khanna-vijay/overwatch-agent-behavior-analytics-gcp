variable "project_id" { type = string }
variable "region" {
  type    = string
  default = "us-central1"
}
variable "spanner_instance" {
  type    = string
  default = "bi-spanner"
}
variable "spanner_processing_units" {
  type    = number
  default = 100
}
variable "bigtable_instance" {
  type    = string
  default = "bi-bigtable"
}
variable "bigtable_zone" {
  type    = string
  default = "us-central1-b"
}
variable "bigtable_nodes" {
  type    = number
  default = 1
}
variable "create_app_engine" {
  type    = bool
  default = true
}
