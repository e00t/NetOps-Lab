# Development

Requirements: Python 3.11+, Node.js 20+, npm. Docker is optional.

## API

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn netops_lab.main:app --reload
pytest
```

## Web client

```bash
cd frontend
npm install
npm run dev
```

## Quality checks

```bash
cd backend && ruff check src tests && pytest
cd frontend && npm run build
```

Contributions should preserve the simulation-only boundary and add tests for state transitions.
