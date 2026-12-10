# SchemeSetu

**Government schemes, matched to you.** A citizen answers ten short questions and gets a set of scheme cards showing how likely they are to qualify for each one, with every condition marked as met, not met or to confirm. They can then chat about any scheme to learn what documents they need and how to apply.

- **Eligibility matching** against central and state schemes, scored per condition, filtered by the user's state
- **Streaming chat answers** grounded in a curated catalogue and official government websites (RAG), with source links
- **Works without an LLM key**: matching is rule-based and chat falls back to catalogue answers
- **Daily data refresh** from trusted government sites (robots.txt respected)
- **Optional accounts** so a user's details follow them across devices
- **Mobile-first web app** (React), served by the API or any static host

## Contents

- [Architecture](#architecture)
- [Quick start (local development)](#quick-start-local-development)
- [Configuration](#configuration)
- [Deploying to production](#deploying-to-production)
- [Production checklist](#production-checklist)
- [Operations](#operations)
- [API reference](#api-reference)
- [How the eligibility score works](#how-the-eligibility-score-works)
- [Project structure](#project-structure)
- [Development](#development)
- [Troubleshooting](#troubleshooting)
- [Data accuracy](#data-accuracy)

## Architecture

```
                    ┌────────────── daily at DAILY_UPDATE_TIME ──────────────┐
 TrustedSites ──► scrapedData() ─┐                                          │
 seed_schemes.json ► seedData() ─┴► chunking() ► embedding() ► upsert() ──► Qdrant
                                                                             │
 POST /api/service  profile ─► retreive(top_k=20, state filter) ─► rules + Groq ─► scheme cards
 POST /api/chat     question ─► retreive(scheme + state)        ─► Groq stream (SSE) ─► answer
```

| Component | Technology | Notes |
|---|---|---|
| API server | FastAPI + Uvicorn, Python 3.11+ | One process; also serves the built web app |
| Web app | React 19 + Vite | Static files in `Frontend/dist` |
| Vector store | Qdrant | Embedded on disk by default (`Backend/DB/qdrant`), or a Qdrant server via `QDRANT_URL` |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` (384-dim) | Downloaded from Hugging Face on first start (about 90 MB) |
| LLM | Groq, default model `openai/gpt-oss-120b` | Optional |
| Database | SQLite via SQLAlchemy (`Backend/DB/schemesetu.db`) | User accounts and saved profiles only |
| Scraper | Scrapy, run in a subprocess | Obeys robots.txt, user agent `SchemeSetuBot/1.0` |

Conversations are kept in the user's browser (`localStorage`), not on the server. The server stores profiles only for users who create an account.

## Quick start (local development)

**Requirements:** Python 3.11+, Node.js 20.19+ or 22.12+, and about 3 GB of free disk for Python dependencies.

```bash
# 1. Backend
cd Backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # optional: set GROQ_APIKEY for AI answers
python app.py                      # http://127.0.0.1:8000 (API docs at /docs)

# 2. Frontend, in a second terminal
cd Frontend
npm ci
npm run dev                        # http://localhost:5173 (proxies /api to the backend)
```

On Windows, if `python` runs an older version, use the launcher instead: `py -3.12 -m venv .venv`.

On first start the backend downloads the embedding model, then indexes the curated catalogue (`Backend/DB/seed_schemes.json`, 52 schemes) into Qdrant. Indexing takes about 10 seconds. Later starts skip this unless the catalogue file has changed.

## Configuration

The backend reads settings from `Backend/.env` (see [`Backend/.env.example`](Backend/.env.example)). Real environment variables take precedence over `.env`, so you can also set them in systemd, Docker or your hosting platform. Every setting is optional; `config.py` is the single source of truth.

### Backend

| Variable | Default | Description |
|---|---|---|
| **LLM** | | |
| `GROQ_APIKEY` | *(empty)* | Groq API key ([console.groq.com/keys](https://console.groq.com/keys)). Turns on AI chat answers and lets the matcher judge scraped pages. `GROQ_API_KEY` also works. |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Any model your key can use ([list](https://console.groq.com/docs/models)). |
| `LLM_REASONING_EFFORT` | `low` | `low`, `medium` or `high`; sent only to reasoning models. Empty uses the model's default. |
| `LLM_TEMPERATURE` | `0.3` | Sampling temperature. |
| `LLM_TIMEOUT_SECONDS` | `45` | Timeout for one Groq request. |
| **Embeddings and vector store** | | |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | For Hindi and regional pages use `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`. After changing it, rebuild the index (see [Upgrading](#upgrading)). |
| `QDRANT_URL` | *(empty)* | Empty runs Qdrant embedded in `Backend/DB/qdrant`. Set a URL to use a Qdrant server or Qdrant Cloud. |
| `QDRANT_API_KEY` | *(empty)* | API key for a Qdrant server. |
| `QDRANT_COLLECTION` | `schemes` | Collection name. |
| **Retrieval and matching** | | |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `800` / `120` | Chunk length and overlap, in characters. Re-index after changing. |
| `RETRIEVE_TOP_K` | `20` | Chunks retrieved when matching a profile. |
| `CHAT_TOP_K` | `6` | Chunks retrieved per chat question. |
| `MAX_SCHEME_CARDS` | `20` | Most cards returned by `/api/service`. |
| `MIN_ELIGIBILITY_TO_SHOW` | `35` | Cards scoring below this percentage are hidden. |
| **Scraping and daily update** | | |
| `ENABLE_DAILY_UPDATE` | `true` | Scrape and re-index once a day. |
| `DAILY_UPDATE_TIME` | `02:00` | 24-hour time, in the **server's local time zone** (set `TZ`). |
| `SCRAPE_MAX_PAGES_PER_SITE` | `15` | Page limit per trusted site. |
| `SCRAPE_DEPTH` | `2` | Link depth from each site's start page. |
| `SCRAPE_TIMEOUT_SECONDS` | `1800` | Time limit for one full scrape. |
| **Auth and admin** | | |
| `JWT_SECRET` | *(generated)* | Signs sign-in tokens. If empty, a random secret is generated once and saved to `Backend/DB/.jwt_secret`. Changing it signs every user out. |
| `JWT_EXPIRE_MINUTES` | `10080` | Token lifetime (7 days). |
| `ADMIN_TOKEN` | *(empty)* | Enables `/api/admin/*`. Empty means admin routes return 403. |
| **Server** | | |
| `HOST` | `127.0.0.1` | Bind address for `python app.py`. Keep it on localhost behind a reverse proxy. |
| `PORT` | `8000` | Port for `python app.py`. |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated origins allowed to call the API from a browser. Only needed when the web app is on a different origin. |

### Frontend (build time)

| Variable | Default | Description |
|---|---|---|
| `VITE_API_URL` | `/api` | Where the web app sends API requests. Leave unset when the backend serves the web app, or in development (Vite proxies `/api`). Set it, e.g. `https://api.example.in/api`, when the web app is hosted separately. Read at **build time**, so rebuild after changing it. |

## Deploying to production

The examples below use Linux with systemd and nginx, the project in `/opt/schemesetu`, and the domain `schemesetu.example.in`. Adapt the paths and names to your server.

### 1. Choose a layout

| Layout | When to use | Setup |
|---|---|---|
| **A. One server (recommended)** | Most deployments | The API serves `Frontend/dist` on the same origin. No CORS configuration. |
| **B. Separate web hosting** | Web app on a CDN or static host | Build with `VITE_API_URL=https://api.example.in/api` and add the web app's origin to `CORS_ORIGINS`. |

### 2. Install

```bash
sudo useradd --system --home /opt/schemesetu --shell /usr/sbin/nologin schemesetu
# copy the project to /opt/schemesetu, then:
cd /opt/schemesetu/Backend
python3 -m venv .venv
# optional, recommended on CPU-only servers: install the CPU build of PyTorch first.
# Otherwise pip pulls the CUDA build, which is several GB.
.venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu
.venv/bin/pip install -r requirements.txt

cp .env.example .env               # fill in, see the checklist below
chmod 600 .env

cd ../Frontend
npm ci
npm run build                      # writes Frontend/dist

sudo chown -R schemesetu:schemesetu /opt/schemesetu
```

Build the web app **before** starting the API: the API serves `Frontend/dist` only if the folder exists when it starts.

### 3. Run the API as a service

Run **exactly one worker**:

- Embedded Qdrant locks its folder to a single process.
- Each worker would run its own daily update.
- SQLite is meant for a single writer.

One worker still serves many users at once, because matching, chat and database work run in a thread pool.

```ini
# /etc/systemd/system/schemesetu.service
[Unit]
Description=SchemeSetu API
After=network-online.target
Wants=network-online.target

[Service]
User=schemesetu
Group=schemesetu
WorkingDirectory=/opt/schemesetu/Backend
# DAILY_UPDATE_TIME uses this time zone
Environment=TZ=Asia/Kolkata
Environment=HF_HOME=/opt/schemesetu/.cache/huggingface
ExecStart=/opt/schemesetu/Backend/.venv/bin/uvicorn app:app --host 127.0.0.1 --port 8000 --workers 1
Restart=on-failure
RestartSec=5
TimeoutStopSec=30

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now schemesetu
curl -s http://127.0.0.1:8000/api/health
```

The API must run from the `Backend` folder (`WorkingDirectory`), because its modules import each other from there. On Windows servers, run the same `uvicorn` command from `Backend` under a service manager such as NSSM.

### 4. Put a reverse proxy in front

The proxy terminates HTTPS, streams chat answers without buffering, rate-limits the routes that cost money or invite abuse, and keeps admin routes private.

```nginx
# /etc/nginx/conf.d/schemesetu.conf
limit_req_zone $binary_remote_addr zone=schemesetu_ai:10m   rate=30r/m;
limit_req_zone $binary_remote_addr zone=schemesetu_auth:10m rate=10r/m;

server {
    listen 80;
    server_name schemesetu.example.in;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name schemesetu.example.in;

    ssl_certificate     /etc/letsencrypt/live/schemesetu.example.in/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/schemesetu.example.in/privkey.pem;

    proxy_http_version 1.1;
    proxy_set_header Connection        "";
    proxy_set_header Host              $host;
    proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;

    # chat answers stream as Server-Sent Events: no buffering, generous read timeout
    location = /api/chat {
        limit_req zone=schemesetu_ai burst=10 nodelay;
        proxy_buffering off;
        proxy_read_timeout 120s;
        proxy_pass http://127.0.0.1:8000;
    }

    location = /api/service {
        limit_req zone=schemesetu_ai burst=10 nodelay;
        proxy_read_timeout 120s;
        proxy_pass http://127.0.0.1:8000;
    }

    location /api/auth/ {
        limit_req zone=schemesetu_auth burst=5 nodelay;
        proxy_pass http://127.0.0.1:8000;
    }

    # admin routes: reachable only from the server itself
    location /api/admin/ {
        allow 127.0.0.1;
        deny all;
        proxy_pass http://127.0.0.1:8000;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
    }
}
```

Tune the rate limits to your traffic. Many mobile users in India share one public IP through carrier NAT, so per-IP limits that are too strict will block real users.

### Scaling beyond one server

- **Vector store:** set `QDRANT_URL` to a Qdrant server so several processes can share the index.
- **Database:** the SQLite URL is fixed in `Backend/DB/database.py`. Running several API instances needs a shared database such as PostgreSQL, which takes a small code change.
- **Daily update:** set `ENABLE_DAILY_UPDATE=false` on every instance except one.

## Production checklist

- [ ] `GROQ_APIKEY` is set, and `/api/health` shows `"llm": {"available": true}`.
- [ ] `JWT_SECRET` is a long random value (`python -c "import secrets; print(secrets.token_urlsafe(48))"`), or `Backend/DB/.jwt_secret` is on persistent storage and backed up.
- [ ] `ADMIN_TOKEN` is a long random value, or left empty to turn admin routes off.
- [ ] The API listens on `127.0.0.1` behind a reverse proxy, and the site is served over HTTPS only.
- [ ] `CORS_ORIGINS` lists only your real web app origins (layout B), or is left at its default (layout A).
- [ ] Rate limits are on for `/api/chat`, `/api/service` and `/api/auth/`. `/api/admin/` is not publicly reachable.
- [ ] `TZ` is set, so the daily update runs at the hour you expect.
- [ ] `Backend/.env` and `Backend/DB/` are readable only by the service user, and `.env` is not in version control.
- [ ] Backups of `Backend/DB/schemesetu.db` (and `.jwt_secret`, if used) are scheduled.
- [ ] Uptime monitoring checks `/api/health`.
- [ ] The server can reach `api.groq.com`, Hugging Face (`huggingface.co` and its download CDN, first start only) and the government sites listed in `Backend/Services/Scraping/scrapedData.py`.
- [ ] `Backend/DB/seed_schemes.json` has been reviewed recently (see [Data accuracy](#data-accuracy)).

## Operations

### Health check

```bash
curl -s https://schemesetu.example.in/api/health
```

```json
{
  "status": "ok",
  "indexed_chunks": 412,
  "llm": { "provider": "groq", "model": "openai/gpt-oss-120b", "available": true, "reason": null },
  "pipeline": { "running": false, "last_started": "…", "last_finished": "…", "last_result": { "…": "…" }, "last_error": null },
  "daily_update": { "enabled": true, "time": "02:00" }
}
```

Alert when the request fails or `indexed_chunks` is `0`. Treat `llm.available: false` as degraded but serving: matching and catalogue answers still work, and `llm.reason` says what's wrong. A non-null `pipeline.last_error` means the last data refresh failed.

### Logs

The API logs to stdout at INFO level, as `time LEVEL logger: message`. Under systemd, run `journalctl -u schemesetu -f`. Useful loggers include `schemesetu.scheduler` (daily update), `schemesetu.qdrant` and `schemesetu.routes.*`.

Personal details travel only in request bodies (`POST`), never in URLs, so they don't appear in access logs.

### Refreshing scheme data

| How | Command |
|---|---|
| Automatically | Every day at `DAILY_UPDATE_TIME`, while `ENABLE_DAILY_UPDATE=true`. The last 3 raw scrapes are kept in `Backend/DB/raw/`. |
| While the server runs | `curl -X POST "http://127.0.0.1:8000/api/admin/refresh" -H "X-Admin-Token: $ADMIN_TOKEN"`. Add `?scrape=false` to re-index the catalogue only. Check progress with `GET /api/admin/status`. |
| With the server stopped | From `Backend`: `python -m Services.rag.pipeline`. Options: `--seed-only`, `--scrape-only`, `--states "All India" Bihar`. |
| After editing the catalogue | Edit `Backend/DB/seed_schemes.json` and restart; it re-indexes automatically when the file changes. |

### Backups

| Path (under `Backend/DB/`) | Contains | Back up? |
|---|---|---|
| `schemesetu.db` | User accounts and saved profiles | **Yes**: the only copy of user data |
| `.jwt_secret` | Token signing key, when `JWT_SECRET` is unset | **Yes**: losing it signs everyone out |
| `seed_schemes.json` | Curated catalogue | Yes (keep it in version control) |
| `qdrant/` | Vector index | No: rebuilt from the catalogue and the next scrape |
| `raw/`, `.seed_fingerprint` | Recent scrapes, index marker | No |

SQLite can be backed up safely while the server runs:

```bash
sqlite3 /opt/schemesetu/Backend/DB/schemesetu.db ".backup '/var/backups/schemesetu-$(date +%F).db'"
```

To restore, stop the service, copy the backup over `schemesetu.db`, then start it.

### Upgrading

1. Update the code.
2. `Backend/.venv/bin/pip install -r Backend/requirements.txt`
3. `cd Frontend && npm ci && npm run build`
4. `sudo systemctl restart schemesetu`, then check `/api/health`.

Tables are created on start, but there are no migrations. A change to an existing table's columns needs a manual migration.

**Changing `EMBEDDING_MODEL`:**

1. Stop the service.
2. Delete `Backend/DB/qdrant/`. On a Qdrant server, delete the collection instead.
3. Start the service; the catalogue is re-indexed automatically.
4. Trigger a full refresh to re-add scraped pages.

## API reference

All routes are under `/api`. Interactive documentation is served at `/docs` (Swagger UI) and `/redoc`. Errors use FastAPI's format, `{"detail": …}`; validation errors return `422` with one entry per field.

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/health` | none | Service, index, LLM and pipeline status |
| `POST` | `/api/service` | optional bearer | Match a profile to schemes and return eligibility cards. Saves the profile for signed-in users. `503` if matching fails. |
| `POST` | `/api/chat` | none | Answer a question, streamed as Server-Sent Events |
| `POST` | `/api/auth/register` | none | Create an account. Returns a token. `409` if the email exists. |
| `POST` | `/api/auth/login` | none | Sign in. Returns a token and the saved profile. |
| `GET` | `/api/auth/me` | bearer | Current user and saved profile |
| `PUT` | `/api/auth/profile` | bearer | Save the user's profile |
| `POST` | `/api/admin/refresh?scrape=true` | `X-Admin-Token` | Start a data refresh in the background. `202`, or `409` if one is running. |
| `GET` | `/api/admin/status` | `X-Admin-Token` | Data refresh status |

Authenticated routes take `Authorization: Bearer <access_token>`.

### Match schemes

```bash
curl -s https://schemesetu.example.in/api/service \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Asha",
    "state": "Bihar",
    "district": "Gaya",
    "dob": "2004-05-17",
    "gender": "female",
    "occupation": "student",
    "annual_income": 150000,
    "caste": "OBC",
    "area": "rural"
  }'
```

| Field | Values |
|---|---|
| `state` | An Indian state or union territory (`Backend/schemas/constants.py`) |
| `dob` or `age` | `YYYY-MM-DD`, or an age from 0 to 120. One is required. |
| `gender` | `male`, `female`, `transgender` |
| `occupation` | `farmer`, `student`, `salaried`, `self_employed`, `business_owner`, `unemployed`, `labourer`, `street_vendor`, `artisan`, `homemaker`, `retired`, `other` |
| `annual_income` | Yearly family income in rupees |
| `caste` | `General`, `EWS`, `OBC`, `SC`, `ST` |
| `area` | `rural`, `urban` |
| `email` | Optional |

The response holds `schemes`, a list of cards. Each card has an `eligibility` score from 0 to 100, a `verdict`, and `criteria` entries marked `met`, `unmet` or `check`. Cards also carry `benefit`, `how_to_apply`, `documents` and `official_url`, plus `ai_used` and `generated_at`.

### Chat (Server-Sent Events)

```bash
curl -N https://schemesetu.example.in/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What documents do I need for PM-KISAN?"}'
```

The body may also include a `profile`, a `scheme` (`id`, `source_id`, `name` from a card) and up to 30 earlier `history` turns. Each event is one JSON line after `data: `:

```
data: {"type": "token", "content": "You need "}
data: {"type": "done", "sources": [{"title": "…", "url": "…"}], "ai": true}
data: {"type": "error", "message": "…"}
```

## How the eligibility score works

Curated schemes carry structured criteria: age, gender, category, income, occupation, rural or urban, state, and free-text conditions. `Backend/Services/eligibility/rules.py` scores them:

- Each criterion is **met**, **not met**, or **to confirm** (e.g. "owns cultivable land"). A "to confirm" counts as half.
- Failing a hard rule (wrong state, over the income limit…) multiplies the score by 0.4.
- While anything is left to confirm, the score stays at or below 79%, so **Highly eligible** always means every listed condition is met.

Scraped pages have no structured rules. With a Groq key, the LLM judges them and drops pages that aren't actually schemes.

## Project structure

```
Backend/    FastAPI API, RAG pipeline, eligibility rules, scraper, SQLite
Frontend/   React + Vite web app
```

| Path | What it does |
|---|---|
| `Backend/app.py` | FastAPI app: startup indexing, daily scheduler, routers, serves the built web app |
| `Backend/config.py` | All settings, read from `.env` |
| `Backend/cli.py` | Terminal chat for testing |
| `Backend/routes/` | `service.py` (`/api/service`), `chat.py` (`/api/chat`, SSE), `auth.py`, `system.py` (health, admin) |
| `Backend/schemas/` | Pydantic models: profile validation, scheme cards, chat, auth, constants |
| `Backend/Services/Scraping/` | `scrapedData.py` (trusted sites by state), `spider.py` (Scrapy), `seedData.py` |
| `Backend/Services/rag/` | `chunking`, `embedding`, `upsert`, `retreive`, `qdrant_store`, `pipeline` |
| `Backend/Services/eligibility/` | `rules.py` (scoring), `matcher.py` (retrieval to cards) |
| `Backend/Services/llm/` | Groq client (streaming and JSON) and prompts |
| `Backend/Services/chat/` | Chat assistant with catalogue fallback |
| `Backend/Services/auth/` | bcrypt password hashing, JWT, FastAPI dependencies |
| `Backend/Services/scheduler/` | Daily scrape and re-index |
| `Backend/DB/` | SQLite models, the seed catalogue, runtime data |
| `Backend/tests/` | Pytest suite |
| `Frontend/src/api/` | One module per backend route group |
| `Frontend/src/hooks/` | `useConversation` (chat state machine), `useAuth`, `useHealth` |
| `Frontend/src/components/` | `chat/`, `wizard/`, `schemes/` (cards, stamp), `layout/`, `auth/`, `common/` |
| `Frontend/src/data/` | Form options (mirror `Backend/schemas/constants.py`), wizard steps, suggestions |

Every backend module exports plain functions you can import and call directly:

```python
from Services.Scraping import scrapedData, seedData
from Services.rag import chunking, embedding, upsert, retreive, run_pipeline
from Services.eligibility import match_schemes, evaluate
from Services.chat import chat_stream
from Services.llm import stream, complete_json
```

`retreive` is the module's real name; keep the spelling when importing.

## Development

| Task | How |
|---|---|
| Run the tests | `cd Backend && python -m pytest -q` |
| Chat in the terminal | `cd Backend && python cli.py` (stop the server first) |
| Build the web app | `cd Frontend && npm run build` |
| Preview the production build | `cd Frontend && npm run preview` |
| Add or change a form option | Change it in both `Backend/schemas/constants.py` and `Frontend/src/data/options.js` |

Embedded Qdrant can be opened by only one process at a time. Stop the server before running `cli.py` or the pipeline command, or set `QDRANT_URL` to use a Qdrant server.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| The sidebar says "AI answers off", or health shows `llm.available: false` | Missing or invalid `GROQ_APIKEY`, or the model isn't available to the key | `llm.reason` names the problem. Fix `.env` and restart. |
| Error saying the Qdrant storage folder is already accessed by another instance | Another process has embedded Qdrant open | Stop the other server, `cli.py` or pipeline run, or use `QDRANT_URL`. |
| The site root returns `{"detail":"Not Found"}` | `Frontend/dist` didn't exist when the API started | Run `npm run build`, then restart the API. |
| Chat answers appear all at once instead of word by word | The reverse proxy buffers the stream | Set `proxy_buffering off` for `/api/chat` (see the nginx example). |
| Users are signed out after a redeploy | The JWT secret changed (`DB/.jwt_secret` wasn't persisted) | Set `JWT_SECRET`, or keep `Backend/DB/` on persistent storage. |
| The first start hangs or fails on an offline server | The embedding model can't be downloaded | Allow `huggingface.co` once, or copy a populated `HF_HOME` cache onto the server. |
| The daily update runs at the wrong hour | `DAILY_UPDATE_TIME` uses the server's time zone | Set `TZ` for the service. |
| CORS errors in the browser (layout B) | The web app's origin isn't allowed | Add it to `CORS_ORIGINS` and restart. |
| `pip install` downloads several GB on Linux | pip picked the CUDA build of PyTorch | Install the CPU build first (see [Install](#2-install)). |

## Data accuracy

The curated catalogue was last reviewed in 2025. Benefit amounts and rules change, especially for state schemes. Every card and answer links to the official website and tells users to confirm there before applying. Review `Backend/DB/seed_schemes.json` regularly, and treat a stale catalogue as a production issue.
