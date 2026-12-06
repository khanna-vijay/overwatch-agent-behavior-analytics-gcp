# Shared foundation for all Behavior Intelligence POCs (local state; POC-specific resources live in pocs/<poc>/infra).
terraform {
  required_version = ">= 1.6"
  required_providers {
    google = { source = "hashicorp/google", version = ">= 7.0" }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

locals {
  labels = { managed-by = "terraform", program = "behavior-intelligence" }
  services = [
    "spanner.googleapis.com", "bigtable.googleapis.com", "bigtableadmin.googleapis.com",
    "translate.googleapis.com", "appengine.googleapis.com", "aiplatform.googleapis.com",
    "run.googleapis.com", "pubsub.googleapis.com", "bigquery.googleapis.com",
    "bigquerydatatransfer.googleapis.com", "modelarmor.googleapis.com", "agentregistry.googleapis.com",
    "iap.googleapis.com", "cloudscheduler.googleapis.com", "secretmanager.googleapis.com",
    "artifactregistry.googleapis.com", "cloudbuild.googleapis.com", "eventarc.googleapis.com",
    "workflows.googleapis.com", "storage.googleapis.com", "logging.googleapis.com",
  ]
}

resource "google_project_service" "svc" {
  for_each           = toset(local.services)
  service            = each.value
  disable_on_destroy = false
}

# Spanner Enterprise (Graph, vector, full-text, graph algorithms need Enterprise; 100 PU is the minimum).
resource "google_spanner_instance" "bi" {
  name              = var.spanner_instance
  config            = "regional-${var.region}"
  display_name      = "Behavior Intelligence POCs"
  edition           = "ENTERPRISE"
  processing_units  = var.spanner_processing_units
  labels            = local.labels
  force_destroy     = true
  depends_on        = [google_project_service.svc]
}

# Bigtable: one SSD node; scale up only for load tests.
resource "google_bigtable_instance" "bi" {
  name                = var.bigtable_instance
  display_name        = "Behavior Intelligence POCs"
  deletion_protection = false
  labels              = local.labels
  cluster {
    cluster_id   = "${var.bigtable_instance}-c1"
    zone         = var.bigtable_zone
    num_nodes    = var.bigtable_nodes
    storage_type = "SSD"
  }
  depends_on = [google_project_service.svc]
}

resource "google_artifact_registry_repository" "containers" {
  location      = var.region
  repository_id = "bi-containers"
  format        = "DOCKER"
  labels        = local.labels
  depends_on    = [google_project_service.svc]
}

# App Engine app: region is permanent. Created once; if the project already has an app, set create_app_engine=false.
resource "google_app_engine_application" "app" {
  count       = var.create_app_engine ? 1 : 0
  location_id = "us-central"
  depends_on  = [google_project_service.svc]
}
