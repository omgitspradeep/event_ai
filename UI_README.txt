SETLIST   /   A local interface for your Event Assistant

1. Stop your existing server with Ctrl+C. Extract this ZIP.
2. Copy gig_ui.py, gig_web (the whole folder), and start_gigs.cmd beside
   main.py in event_ai. Keep your existing private folder and Python files.
3. Double-click start_gigs.cmd. Leave the terminal open.
4. Visit http://127.0.0.1:8000 and click Search events.

The launcher uses .venv when available. If you use another environment,
activate it in Command Prompt in event_ai and run start_gigs.cmd there.
For faster searches run set USE_OLLAMA=0 before starting the launcher.
For offline practice, use these commands instead in the activated environment:
  set FEED=demo
  set USE_OLLAMA=0
  set CALENDAR=preview
  python -m uvicorn gig_ui:app
Demo events are fictional and approvals stay local.

Using the page
Add an artist or style with Enter or +. Click a tag to remove it.
Search replaces the shortlist. The small x hides a row for this search.
Clear results leaves your approved list and search history intact.
Times use the browser's time zone. Travel is a manual buffer.
Your saved style and venue stay in this browser and are sent only if selected.
Approve one gig per click. Confirm to request a Google Calendar entry.
You still need to arrange tickets. Preview-only API requests are drafts.
Google Calendar needs private/credentials.json and a successful sign-in:
  python -m pip install -r google.txt
  python google_login.py
Use Retry calendar for a pending live event. Configured means a token file
exists and Google mode is enabled. Check the individual event for success.
Keep private/ confidential. This is a single-user localhost application.

How to learn from the code
gig_web/index.html   Form, two tables' containers and confirmation dialog
gig_web/style.css    Colours, typography and mobile layout
gig_web/app.js       readSearch builds JSON, confirmEvent sends approval,
                     render redraws the lists.
gig_ui.py            Serves the page and API, reads existing SQLite records,
                     filters approved IDs before ranking and calls run_decision.
This entry point uses the supplied project's agents. If you later add workflow
steps, update the graph here as well. Postman /search and /approve still work.
To return to the original server, stop this one and run main:app as before.
