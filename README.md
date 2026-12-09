# Local event assistant

Open the PDF at page 4. In Windows Command Prompt, from this folder:

    python -m venv .venv
    .venv\Scripts\activate
    python -m pip install -r requirements.txt
    python verify.py
    python -m uvicorn main:app --host 127.0.0.1 --port 8000

Import EventAssistant.postman_collection.json into Postman Desktop.
Send Health, Search and Preview. Or visit http://127.0.0.1:8000/docs.
The included collection sends previews and declines only. Use a new request for a real write.

Set variables in the server terminal before restarting:
FEED=live for Jazz Live UK, USE_OLLAMA=1 for local qwen3.5:4b,
SEMANTIC=1 after installing semantic.txt. The PDF covers Google desktop OAuth,
google.txt, credentials, consent and the separate write_calendar flag.

Single-user, local-only prototype. Ticket checkout is manual. Keep private/ local.
Listings credit: [Jazz Live UK](https://clubgre2jazz.com/uk/whats-on/).
See [source terms](https://clubgre2jazz.com/uk/developers/) for CC BY 4.0
attribution and exceptions. The program filters and ranks the listings.
