#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

export PYTHONPATH="${ROOT_DIR}/apps/api:${ROOT_DIR}/apps/worker:${ROOT_DIR}/packages/shared/python"
export API_ENV_FILE="${ROOT_DIR}/apps/api/.env"

cd "${ROOT_DIR}"

if [ -f "${API_ENV_FILE}" ]; then
  set -a
  source "${API_ENV_FILE}"
  set +a
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 not found. Install Python 3.11+ first."
  exit 1
fi

VENV_DIR="${ROOT_DIR}/.venv"
if [ ! -d "${VENV_DIR}" ]; then
  python3 -m venv "${VENV_DIR}"
fi
source "${VENV_DIR}/bin/activate"

python -m pip install --upgrade pip
python -m pip install -r "${ROOT_DIR}/apps/api/requirements.txt" -r "${ROOT_DIR}/apps/worker/requirements.txt"

docker compose up -d

python -m uvicorn app.main:app --reload --port 8000 --app-dir "${ROOT_DIR}/apps/api" &
API_PID=$!

(
  cd "${ROOT_DIR}/apps/worker"
  python -m celery -A worker.celery_app:celery_app worker --loglevel=info --concurrency=2 --pool=solo \
    --queues=celery
) &
WORKER_PID=$!

cd "${ROOT_DIR}/apps/web"
npm install
npm run dev &
WEB_PID=$!

trap "kill ${API_PID} ${WORKER_PID} ${WEB_PID}" EXIT
wait
