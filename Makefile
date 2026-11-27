# Shortcuts (macOS/Linux, or Windows with make installed). Windows users can copy the commands.
.PHONY: install sample run metrics test api dashboard up

install:
	pip install -r requirements-dev.txt && pip install -e .

sample:
	python -m labor_platform sample

run:
	python -m labor_platform run --sample-if-missing

metrics:
	python -m labor_platform metrics

test:
	python -m pytest -q

api:
	uvicorn labor_platform.api:app --reload

dashboard:
	streamlit run dashboard/app.py

up:
	docker compose up -d db && docker compose run --rm pipeline && docker compose up -d api dashboard
