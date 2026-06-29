"""A tiny todo app backed by Postgres.

Single file on purpose: it is a deploy demo, not an architecture demo. State
lives entirely in Postgres so the app container stays stateless and can be
redeployed / scaled without losing todos.
"""
import os
import html

import psycopg
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, RedirectResponse, PlainTextResponse

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://todo:todo@localhost:5432/todo")

app = FastAPI()


def db():
    # One short-lived autocommit connection per request. Plenty for a demo;
    # swap for a pool if you ever put real load on it.
    return psycopg.connect(DATABASE_URL, autocommit=True)


@app.on_event("startup")
def init_db():
    with db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS todos (
                id         SERIAL PRIMARY KEY,
                text       TEXT NOT NULL,
                done       BOOLEAN NOT NULL DEFAULT FALSE,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )


@app.get("/health", response_class=PlainTextResponse)
def health():
    # Dokploy / Traefik health check hits this. Verifies the DB too.
    with db() as conn:
        conn.execute("SELECT 1")
    return "ok"


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Todos</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
  :root {{ --bg:#000; --card:#0b0d0c; --line:#1c2420; --emerald:#34d399; --muted:#7b8a83; --text:#e7ece9; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; min-height:100vh; background:var(--bg); color:var(--text);
         font-family:Montserrat,system-ui,sans-serif; display:flex; justify-content:center; padding:48px 16px; }}
  .wrap {{ width:100%; max-width:560px; }}
  h1 {{ font-size:28px; font-weight:700; margin:0 0 2px; letter-spacing:-.02em; }}
  h1 span {{ color:var(--emerald); }}
  .sub {{ color:var(--muted); font-size:13px; margin-bottom:28px; }}
  form.add {{ display:flex; gap:10px; margin-bottom:22px; }}
  input[type=text] {{ flex:1; background:var(--card); border:1px solid var(--line); color:var(--text);
         border-radius:10px; padding:13px 15px; font:inherit; font-size:15px; outline:none; }}
  input[type=text]:focus {{ border-color:var(--emerald); }}
  button.add {{ background:var(--emerald); color:#04130d; border:0; border-radius:10px; padding:0 20px;
         font:inherit; font-weight:600; cursor:pointer; }}
  ul {{ list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:8px; }}
  li {{ display:flex; align-items:center; gap:12px; background:var(--card); border:1px solid var(--line);
         border-radius:10px; padding:12px 14px; }}
  li .ttext {{ flex:1; font-size:15px; }}
  li.done .ttext {{ color:var(--muted); text-decoration:line-through; }}
  .iconbtn {{ background:transparent; border:0; cursor:pointer; color:var(--muted); font:inherit; font-size:14px; padding:6px; }}
  .check {{ width:22px; height:22px; border-radius:6px; border:1px solid var(--line); background:transparent;
         cursor:pointer; display:grid; place-items:center; color:var(--emerald); font-size:13px; }}
  li.done .check {{ background:rgba(52,211,153,.12); border-color:var(--emerald); }}
  .empty {{ text-align:center; color:var(--muted); border:1px dashed var(--line); border-radius:12px;
         padding:48px 20px; font-size:15px; }}
  .empty .big {{ font-size:34px; margin-bottom:10px; opacity:.5; }}
  .foot {{ color:#3c4641; font-size:12px; text-align:center; margin-top:34px; }}
</style>
</head>
<body>
  <div class="wrap">
    <h1>todo<span>.</span></h1>
    <div class="sub">deployed on a hardened VPS with Dokploy, behind a Cloudflare Tunnel</div>
    <form class="add" method="post" action="/add">
      <input type="text" name="text" placeholder="What needs doing?" autocomplete="off" autofocus required>
      <button class="add" type="submit">Add</button>
    </form>
    {body}
    <div class="foot">{count}</div>
  </div>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
def index():
    with db() as conn:
        rows = conn.execute("SELECT id, text, done FROM todos ORDER BY done, created_at DESC").fetchall()

    if not rows:
        body = '<div class="empty"><div class="big">&#9675;</div>No todos yet. Add your first one above.</div>'
        count = ""
    else:
        items = []
        for tid, text, done in rows:
            cls = " class=\"done\"" if done else ""
            mark = "&#10003;" if done else ""
            safe = html.escape(text)
            items.append(
                f'<li{cls}>'
                f'<form method="post" action="/toggle/{tid}"><button class="check" type="submit">{mark}</button></form>'
                f'<span class="ttext">{safe}</span>'
                f'<form method="post" action="/delete/{tid}"><button class="iconbtn" type="submit">delete</button></form>'
                f'</li>'
            )
        body = "<ul>" + "".join(items) + "</ul>"
        open_n = sum(1 for _, _, d in rows if not d)
        count = f"{open_n} open &middot; {len(rows)} total"

    return PAGE.format(body=body, count=count)


@app.post("/add")
def add(text: str = Form(...)):
    text = text.strip()
    if text:
        with db() as conn:
            conn.execute("INSERT INTO todos (text) VALUES (%s)", (text,))
    return RedirectResponse("/", status_code=303)


@app.post("/toggle/{tid}")
def toggle(tid: int):
    with db() as conn:
        conn.execute("UPDATE todos SET done = NOT done WHERE id = %s", (tid,))
    return RedirectResponse("/", status_code=303)


@app.post("/delete/{tid}")
def delete(tid: int):
    with db() as conn:
        conn.execute("DELETE FROM todos WHERE id = %s", (tid,))
    return RedirectResponse("/", status_code=303)
