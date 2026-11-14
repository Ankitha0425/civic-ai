# CivicMind web app and API v2

A browser front end and HTTP back end so people outside the project can use CivicMind and review its answers. Officers, examiners and testers can:
- ask questions;
- see the value, its source data or the quoted report page;
- mark each answer right or wrong.

Everything runs on this laptop with free software. No paid service is used.

## Start it

```
.venv-py313\Scripts\python.exe scripts/serve.py                    # this computer: http://127.0.0.1:8000
.venv-py313\Scripts\python.exe scripts/serve.py --llm qwen2.5:3b   # also offer the free local-AI mode
```

| Option | Effect |
|---|---|
| `--llm MODEL` | Offers "Verified + local AI" (free Ollama model; Ollama must be running and the model pulled once with `ollama pull qwen2.5:3b`). Without it, only the verified mode is shown. |
| `--lan` | Listens on the network, so people on the same Wi-Fi can open `http://<laptop-IP>:8000`. |
| `--access-key KEY` | Browsers must enter KEY once (stored in that browser). **Always use with `--lan` or a tunnel.** |
| `--port N` | Port (default 8000). |

## Giving access to external reviewers (free options)

| Situation | How |
|---|---|
| Same room / same Wi-Fi | `scripts/serve.py --lan --access-key <key>` and share the printed address and the key. Windows may ask to allow Python through the firewall: allow on *private* networks only. |
| Reviewers elsewhere | A free Cloudflare quick tunnel: install `cloudflared` (free, no account needed for quick tunnels), run `scripts/serve.py --access-key <key>`, then `cloudflared tunnel --url http://localhost:8000`. Share the printed `https://….trycloudflare.com` address and the key. The address changes every time it starts. |

In every case:
- **The laptop must stay on and awake** while reviewers use the app.
- **Stop the server** (Ctrl+C) when the review session ends.

## What reviewers see

| Tab | Content |
|---|---|
| **Ask** | Question box, mode choice, example questions by topic. Every answer shows:<ul><li>a badge: *Computed from trusted data*, *Quoted from an approved report*, *Answered in parts* or *Cannot answer*;</li><li>the value (with the dataset id and SHA-256), or verbatim quotes with page number and a link to the report;</li><li>caveats;</li><li>"How this was answered" (the router trace);</li><li>review buttons.</li></ul> |
| **Wards** | All 198 BBMP wards with the names used in the BWSSB files and how each was matched (exact, transliteration, …). Ward 85 is marked *refused*. "Ask" opens a question for that ward. |
| **Data & limits** | Trusted and refused periods, the approved reports, the sealed-test results of every configuration, and the known limits in plain language. |
| **My reviews** | The reviewer's own submitted judgements, kept in that browser. |

## Reviewer feedback

Each review is appended to `data/feedback/feedback.jsonl` on the laptop. This file is git-ignored because it may contain reviewers' names.

A record contains:
- the question, answer and mode;
- the verdict: correct, wrong value, should have refused, should have answered, or unclear;
- optional fields: correct value, comment and reviewer name.

Export the reviews:

```
.venv-py313\Scripts\python.exe scripts/export_feedback.py      # -> eval/review/feedback.csv (opens in Excel)
```

Feedback is review material only. It never changes answers, data or the sealed evaluation sets automatically. A disagreement becomes a change only through the usual process: an adjudication or audit entry, a new manifest version, and a re-run.

## API v2

`/api/v1/query` is unchanged. v2 serves exactly the configuration that was evaluated. `tests/test_api_v2.py` checks that v2 returns the same status, route, code and text as R0 for every fifth dev.v3.2 question.

| Endpoint | Purpose |
|---|---|
| `GET /api/v2/status` | Document index state, LLM option (enabled / reachable), sealed-test results. Always open. |
| `GET /api/v2/catalog` | Trusted coverage, approved reports, 198 wards, example questions. |
| `POST /api/v2/ask` `{"question": "...", "mode": "verified" \| "verified_llm"}` | Answer or refusal. Returns `route`, `answer_text`, `code`, `result` (value, unit, periods, datasets), `citations`, `parts`, `caveats`, `trace`, `llm_used`, `latency_ms`. |
| `POST /api/v2/feedback` | One reviewer judgement. |
| `GET /docs` | Interactive API documentation (OpenAPI). |

When an access key is set, every v2 endpoint except `status` requires the header `X-Access-Key`.

## Limits of the web app

- **Local-AI mode is slow on this laptop's CPU.**
  - Typically 30–90 s per question, and one LLM question at a time.
  - While it runs, other questions wait, because the document index is shared under one lock.
  - Use verified mode for live demonstrations.
- **No user accounts.** The access key is shared. Anyone with the key can ask questions and submit reviews, and reviewer names are self-declared.
- **No HTTPS on the LAN.** Use the Cloudflare tunnel (HTTPS) for anything beyond a trusted local network.
- **One machine.** If the laptop sleeps or the server stops, the app is unavailable. Nothing is hosted elsewhere.
