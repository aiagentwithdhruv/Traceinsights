.PHONY: dev seed migrate

ROOT_DIR := $(shell pwd)

dev:
	bash scripts/dev.sh

migrate:
	cd apps/api && PYTHONPATH="$(ROOT_DIR)/apps/api" "$(ROOT_DIR)/.venv/bin/alembic" -c alembic.ini upgrade head

seed:
	PYTHONPATH=apps/api:packages/shared/python "$(ROOT_DIR)/.venv/bin/python" apps/api/scripts/generate_demo_data.py

import-moltbook:
	PYTHONPATH=apps/api:packages/shared/python "$(ROOT_DIR)/.venv/bin/python" apps/api/scripts/import_moltbook.py --input moltbook_posts.json

poll-moltbook:
	PYTHONPATH=apps/api:packages/shared/python "$(ROOT_DIR)/.venv/bin/python" apps/api/scripts/poll_moltbook.py --input moltbook_posts.json --interval 600
