.PHONY: demo test infra locator failure
demo:
	python -m agent --goal all
test:
	python -m pytest -q
infra:
	python -m agent --goal valid_login --fault infra
locator:
	python -m agent --goal valid_login --fault locator
failure:
	python -m agent --goal valid_login --fault assertion
