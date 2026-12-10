# Personal Event Assistant

Find up to three events that fit your interests, budget and available time. Choose whether a saved preference should influence the ranking, review the shortlist and add an event to Google Calendar only when you approve it.

For example, two London jazz concerts might both fit a £50 budget. With no venue preference, the earlier concert wins a tie. Enable a preference for Room B and the assistant can put the later concert first.

The application runs locally for one user. **Live discovery currently covers UK jazz** through [Jazz Live UK](https://clubgre2jazz.com/uk/whats-on/). A fictional London catalogue lets you try the workflow without accounts or API keys. Ticket purchases remain with the event provider.

[Quick start](#quick-start) · [Postman walkthrough](#postman-walkthrough) · [Workflow](#workflow) · [Live configuration](#live-configuration) · [Google Calendar](#google-calendar) · [Testing](#testing)

## Quick start

Use Python 3.12, Git and a Windows terminal. Run commands from the project folder. The initial package installation needs internet access.

### 1. Clone and create a virtual environment

```shell
git clone https://github.com/omgitspradeep/event_ai.git
cd event_ai
python -m venv .venv
```

### 2. Start the demo

Choose the block for your terminal. Keep the server running while you use the app.

**Command Prompt**

```bat
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
set "FEED=demo"
set "USE_OLLAMA=0"
set "SEMANTIC=0"
set "CALENDAR=preview"
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

**PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:FEED = "demo"
$env:USE_OLLAMA = "0"
$env:SEMANTIC = "0"
$env:CALENDAR = "preview"
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### 3. Try a search

Open the [web interface](http://127.0.0.1:8000/), choose London, enter jazz and set a £50 budget. Try the same search with Room B enabled under saved preferences. You can also use [Swagger UI](http://127.0.0.1:8000/docs) or Postman.

Stop the server with **Ctrl+C** before changing modes. Restart it from the terminal where you set the variables. A new terminal may need the virtual environment activated again.

## Postman walkthrough

Use `http://127.0.0.1:8000` as the base URL. For POST requests choose **Body → raw → JSON**. You can also import `EventAssistant.postman_collection.json` when included in your checkout.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Inspect the selected feed, model settings and calendar mode |
| POST | `/search` | Rank events and save the shortlist |
| POST | `/approve` | Decline, preview or request a calendar entry |
| GET | `/approved` | View locally saved approvals and their calendar status |

### Check the configuration

Send [GET /health](http://127.0.0.1:8000/health). A fresh demo installation reports settings like these.

```json
{
  "status": "running",
  "feed": "demo",
  "ollama_requested": false,
  "semantic_requested": false,
  "calendar": "preview",
  "token_present": false
}
```

The requested flags describe configuration. Check the actual search response for the discovery route and matches. A token file can exist even when Google access has expired.

### Search and compare preferences

Send `POST /search` with this body.

```json
{
  "location": {"city": "London", "country_code": "GB"},
  "interests": ["jazz", "blues"],
  "budget": {"max": 50, "currency": "GBP"},
  "use_user_pref_info": true,
  "user_pref_info": {
    "preferred_style": "bebop",
    "preferred_venue": "Room B"
  },
  "include_unknown_prices": true
}
```

Repeat with `use_user_pref_info` set to `false`. The coordinator then ignores the supplied preferences. On a fresh demo database with semantic matching off, expect the following results.

| Event | Starting price | Preferences on | Preferences off |
| --- | --- | --- | --- |
| Bebop Trio, Room B | £18 | 1st · 80 points | 2nd · 74 points |
| Swing Night, Room A | £15 | 2nd · 74 points | 1st · 74 points |
| Open Jazz Jam, Room C | Unknown | 3rd · 24 points | 3rd · 24 points |

Bebop Trio earns three points for the style and three for the venue. When preferences are off, Swing Night wins the tie because it starts earlier. Already approved events can change these results.

For live listings, try a preferred venue such as Blue Note London. A preference adds points only when the event matches it. No artist or venue has a guaranteed position.

The response includes `search_id`, `candidates_checked`, `matched`, `feasible` and `options`. Each option includes its ID, rank, score and matching evidence. Keep the **search ID and event ID from the same response**.

#### Optional time and price constraints

- Set `include_unknown_prices` to `false` to exclude unpriced events. A missing price is never treated as free.
- Supply `availability` as a list of objects with `start` and `end` ISO 8601 timestamps including UTC offsets. The event and travel must fit in one window.
- Set `travel_minutes` to the one-way allowance and `duration_minutes` to the assumed duration when the listing has no usable finish time. The default duration is 120 minutes.
- The budget applies to the listed starting price. Check booking fees, availability and travel costs separately. The assistant does not read your diary for clashes.

### Preview an event

Send `POST /approve`. Replace both placeholders with values from your latest shortlist.

```json
{
  "search_id": "YOUR_SEARCH_ID",
  "event_id": "YOUR_EVENT_ID",
  "approved": true,
  "write_calendar": false
}
```

A successful preview returns `status: preview` and a `calendar_preview` object. Inspect the title, location and times. The preview stays out of Google Calendar.

| `approved` | `write_calendar` | Result |
| --- | --- | --- |
| `false` | `false` | Decline the selection |
| `true` | `false` | Prepare a calendar preview |
| `true` | `true` | Save the selection locally and request a calendar write |

Use JSON booleans without quotation marks. For a real write, complete the [Google Calendar setup](#google-calendar) and select a future live event.

## Workflow

FastAPI accepts the request from the browser or Postman. LangGraph coordinates the search specialists through shared state. The search ends after the shortlist is saved. Approval begins with a separate request.

```mermaid
flowchart TD
    A[Browser or Postman] -->|POST /search| B[FastAPI validation]
    subgraph Search [LangGraph search]
        C[Discovery] --> D[Preference matching]
        D --> E[Feasibility checks]
        E --> F[Exclude approved events and rank]
        F --> G[save_search]
    end
    B --> C
    G --> H[(SQLite)]
    G --> I[User reviews shortlist]
    I -->|POST /approve| J[Booking agent]
    H -->|Stored selection| J
    J -->|Declined or invalid| K[Return status]
    J -->|Approved| L[Confirmation agent]
    L -->|Preview| M[Return draft]
    L -->|Eligible live write| N[Google Calendar]
```

The coordinator defines the order of execution. Optional models support discovery, explanation and matching. Python rules enforce the budget, time limits and approval checks.

### Project files

| File | Responsibility |
| --- | --- |
| `main.py` | FastAPI routes and browser interface |
| `models.py` | Pydantic request schemas and validation |
| `workflow.py` | LangGraph state, execution order and approval routing |
| `agents/discovery.py` | Find candidate events directly or with an Ollama tool call |
| `agents/search.py` | Match, filter, rank and save the search |
| `agents/approval.py` | Validate the selection and coordinate confirmation |
| `tools/feed.py` | Read demo events or cached live listings |
| `tools/matching.py`, `tools/checks.py`, `tools/rank.py` | Calculate relevance, eligibility and scores |
| `tools/booking.py`, `tools/calendar_api.py` | Check the chosen event and prepare or send its calendar entry |
| `storage.py` | Save and retrieve searches, decisions, approvals and receipts |
| `google_login.py` | Authorise the selected Google account |
| `verify.py` | Run local regression checks |

### How ranking works

Only events matching a current interest can qualify. The assistant filters by city, time and budget before returning up to three options.

| Signal | Points |
| --- | ---: |
| Known starting price within budget | 50 |
| Explicit phrase match or semantic-only match | 20 or 10 |
| Each current interest matched explicitly, up to three | 4 |
| Each enabled saved preference matched, up to two | 3 |

Scores are rule-based points. Ties use the earlier start time, followed by event ID. A preferred venue cannot bring back an event removed by the feasibility checks.

## Live configuration

The live feed, Ollama, semantic matching and Google Calendar can be enabled independently. To explore live events without models or calendar access, change only `FEED` to `live` in the demo commands.

### Optional Ollama support

Install [Ollama](https://ollama.com/), start its local service and download the configured model. The application defaults to `qwen3.5:4b`. Set `MODEL` to a different installed tool-capable model if needed.

```shell
ollama pull qwen3.5:4b
ollama list
```

With `USE_OLLAMA=1`, the discovery agent can request a search tool and the ranking stage can select an explanation label. If the discovery proposal is invalid, the application can fall back to direct retrieval.

### Optional semantic matching

With `SEMANTIC=0`, the matcher looks for normalised phrases in the title, artist and style. For a jazz query, “London Jazz Night” matches directly. “Bebop Live Concert” may also match if semantic matching is enabled.

The optional [all-MiniLM-L6-v2 model](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) converts text into vectors. The matcher accepts an explicit phrase or a maximum cosine similarity of at least 0.55. The first model download needs internet access.

```powershell
python -m pip install -r semantic.txt
$env:SEMANTIC = "1"
python -m uvicorn main:app --reload
```

In Command Prompt use `set "SEMANTIC=1"`. Check `semantic_requested` in the health response and inspect `match_type` and `similarity` in search results.

Semantic matching can only compare retrieved listings. Supporting football, for example, requires a source that supplies football events. To evaluate semantic matching, compare both modes using the same catalogue, queries and relevance judgements.

## Google Calendar

### Connect an account

1. Enable the Google Calendar API in a [Google Cloud project](https://console.cloud.google.com/). Follow the [Google Python setup guide](https://developers.google.com/workspace/calendar/api/quickstart/python) for OAuth configuration.
2. Configure the consent screen. For an external app in testing, add the Google account you intend to use as a test user.
3. Configure the scope `https://www.googleapis.com/auth/calendar.events.owned`. Create a **Desktop app** OAuth client.
4. Create a local `private` folder if needed. Save the downloaded OAuth client file as `private/credentials.json`.
5. Run the following commands. Sign in with the intended account and review the requested permission.

```shell
python -m pip install -r google.txt
python google_login.py
```

Successful authorisation creates `private/token.json`. The app creates `private/events.db` when it first accesses SQLite.

**Keep the entire `private/` directory out of Git.** It contains credentials, account tokens, local history and cached data. Check `.gitignore` before committing. Run this single-user application on localhost.

### Start live mode with Ollama and Google Calendar

Use one of the following blocks after setup. Set `USE_OLLAMA` to `0` if you want direct discovery. Set `SEMANTIC` to `1` if you installed the optional encoder.

**Command Prompt**

```bat
set "FEED=live"
set "USE_OLLAMA=1"
set "SEMANTIC=0"
set "CALENDAR=google"
python -m uvicorn main:app --reload
```

**PowerShell**

```powershell
$env:FEED = "live"
$env:USE_OLLAMA = "1"
$env:SEMANTIC = "0"
$env:CALENDAR = "google"
python -m uvicorn main:app --reload
```

### Save an approved event

Run a fresh live search. Copy the returned IDs into this `POST /approve` request.

```json
{
  "search_id": "YOUR_LIVE_SEARCH_ID",
  "event_id": "YOUR_LIVE_EVENT_ID",
  "approved": true,
  "write_calendar": true
}
```

Read the returned status. When available, open `calendar_link` and check the title, date and local time in the intended account. Adding an event records your plan to attend. You still need to arrange tickets.

| Status | Meaning |
| --- | --- |
| `preview` | A draft was prepared locally. |
| `demo_preview_only` | The event is fictional and cannot be sent to Google. |
| `calendar_disabled` | The selection was saved locally with Google writes disabled. |
| `calendar_unconfirmed` | The app could not confirm the write. Check the calendar before retrying. |
| `calendar_added` | The app confirmed the new entry. |
| `already_in_calendar` | The app recognised a previous write from a receipt or a matching calendar entry. |
| `declined` | The user declined the selection. |
| `search_not_found` | The supplied search ID was unavailable in this database. |
| `event_not_in_search` | The selected event was absent from the stored shortlist. |
| `expired_or_invalid_start` | The start time had passed or could not be validated. |

A stable calendar ID helps the app recognise retries. A previous receipt can remain locally even after a user manually deletes the Google entry.

## Local storage

`storage.py` manages SQLite in `private/events.db`.

| Table | Contents |
| --- | --- |
| `searches` | Search ID and saved shortlist |
| `decisions` | Selection and confirmation status history |
| `approved_events` | Locally retained approvals and their latest calendar status |
| `receipts` | Confirmed calendar results keyed by event occurrence |

For a valid preview, the Booking Agent records `approved` and the Confirmation Agent records `preview` through `storage.record()`. These two rows describe two stages of one request. A preview alone does not add an event to the persistent approved list.

Inspect the most recent decisions in a SQLite client.

```sql
SELECT search_id, event_id, status, recorded_at
FROM decisions
ORDER BY rowid DESC
LIMIT 10;
```

## Testing

Run the regression checks from the activated project environment.

```shell
python verify.py
```

The script uses temporary storage, fictional events and simulated calendar responses. It checks filtering, approval, expired selections and retries. To verify a live write, inspect the resulting Google Calendar entry separately.

For development logs, stop the existing server and restart it with debugging enabled.

```shell
python -m uvicorn main:app --reload --log-level debug
```

| Symptom | What to check |
| --- | --- |
| Unexpected mode | Check `/health` and restart from the terminal where you set the variables. |
| Empty shortlist | Try London and jazz, broaden your time window, check unknown-price settings and review previous approvals. |
| HTTP 422 | Check the JSON structure, boolean values and timezone offsets in `/docs`. |
| Google access denied | Check the OAuth test-user list, account and scope. Run `python google_login.py` again if needed. |
| Missing optional package | Activate the correct environment and install `semantic.txt` or `google.txt`. |

## Data and attribution

Live listing facts come from [Jazz Live UK](https://clubgre2jazz.com/uk/developers/). The assistant filters and ranks these records locally and can reuse cached data for 24 hours. Check the original listing before travelling. Follow the provider’s [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) attribution terms for covered facts. Photos, third-party text and ticket links have separate terms.
