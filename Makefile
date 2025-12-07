lint: comic_panel_splitter.py
	ruff format && ruff check && mypy . && pylint *.py
