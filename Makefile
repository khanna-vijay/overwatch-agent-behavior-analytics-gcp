# Overwatch: top-level workflow. POC targets live in pocs/overwatch/Makefile (and mk/*.mk).
POC ?= overwatch
-include .env
export

.PHONY: help test lint up seed demo pause destroy

help:            ## list targets
	@grep -hE '^[a-z-]+:.*##' Makefile | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

test:            ## unit tests (offline, no cloud)
	uv run pytest -q -m "not integration"

lint:            ## ruff
	uv run ruff check shared datagen pocs

up:              ## shared infra (APIs, Spanner, Bigtable, buckets, SAs) + POC infra  [creates billable resources]
	cd infra/terraform && terraform init -input=false && terraform apply -var project_id=$(PROJECT_ID)
	$(MAKE) -C pocs/$(POC) infra

seed:            ## generate + load synthetic data
	$(MAKE) -C pocs/$(POC) data-all

demo:            ## deploy detection services, agents and console
	$(MAKE) -C pocs/$(POC) detect-up deploy-agents

destroy:         ## remove all billable resources
	-$(MAKE) -C pocs/$(POC) destroy
	cd infra/terraform && terraform destroy -var project_id=$(PROJECT_ID)
