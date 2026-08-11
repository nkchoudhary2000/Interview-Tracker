.PHONY: setup seed test run clean

setup:
	python -m pip install --upgrade pip
	pip install -r requirements.txt

seed:
	python seed.py

test:
	pytest -v tests/

run:
	python run.py

clean:
	rm -rf __pycache__ */__pycache__ .pytest_cache *.db
