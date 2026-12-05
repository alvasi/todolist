# Frontend + API (time to lock in)

See the repository root [README.md](../README.md) for setup, API, Docker, indexes, and demo notes.

Quick local:

```bash
# API
cd api
export DATABASE_URL=... SECRET_KEY=dev-secret-key FLASK_ENV=development FLASK_APP=app.api
flask run --host=127.0.0.1 --port=5001

# UI
npm install && npm run dev
```
