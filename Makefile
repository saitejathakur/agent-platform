.PHONY: install dev test run

install:
	pip install -r requirements.txt

dev:
	uvicorn app.main:app --reload

test:
	pytest -q

demo:
	python examples/client.py
