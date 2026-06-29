# dokploy-todo-demo

A deliberately tiny todo app (FastAPI + Postgres) used as the "deploy your first
app" demo for the **Securing a VPS** blog series. State lives entirely in
Postgres, so the app container is stateless and safe to redeploy.

- `main.py` — the whole app (server-rendered HTML, OLED theme)
- `Dockerfile` — single-stage build, serves on `:8000`
- `docker-compose.yml` — local stack (app + postgres) for testing
- `/health` — health endpoint (also checks the DB), for Traefik/Dokploy

## Run locally

```bash
docker compose up --build
# open http://localhost:8000
```

## Deploy on Dokploy (the blog walks through this)

1. Create a **Project**.
2. Add a **Postgres** database service. Note its connection string.
3. Add an **Application** pointing at this Git repo (Dockerfile build).
4. Set env `DATABASE_URL` to the Postgres connection string.
5. Give it a **domain** (e.g. `todo.example.com`), port `8000`.
6. Deploy. Then add a matching Cloudflare Tunnel ingress entry so it is reachable
   without opening any inbound ports.
