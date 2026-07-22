.PHONY: install run test evaluate

install:
	python -m pip install -r requirements-dev.txt
	python -m spacy download en_core_web_sm

run:
	uvicorn backend.app.main:app --reload

test:
	pytest

evaluate:
	python -m evaluation.evaluate
