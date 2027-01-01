.PHONY: install test lint fmt terraform-fmt terraform-validate simulate

install:
	python -m pip install -e '.[dev]'

test:
	pytest

lint:
	ruff check src tests

fmt:
	ruff format src tests

terraform-fmt:
	terraform -chdir=terraform fmt -recursive -check

terraform-validate:
	@for d in terraform/environments/dev terraform/environments/prod; do terraform -chdir=$$d init -backend=false -input=false && terraform -chdir=$$d validate; done

simulate:
	PYTHONPATH=src python -m cloudsentinel.cli --scenario lambda_failure --dry-run
