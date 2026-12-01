.PHONY: install build-ui run dev test train figures notebook slides

install:
	uv sync --python 3.12
	cd frontend && npm install

build-ui:
	cd frontend && npm run build

run:
	./start.sh

dev:
	uv run uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000

test:
	uv run pytest -v
	cd frontend && npm test -- --run

train:
	uv run python -m ml.prepare_doclaynet
	uv run python -m ml.train_custom_cnn
	uv run python -m ml.run_yolo_study

figures:
	uv run python -m ml.generate_figures_fr

notebook:
	uv run python -m ml.build_and_run_notebook

slides:
	uv run python -m presentation.build_presentation
