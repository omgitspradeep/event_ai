"use strict";
const el = id => document.getElementById(id);
const interests = new Set(["jazz"]);
const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
const date = new Intl.DateTimeFormat("en-GB", {
  weekday: "short", day: "numeric", month: "short", year: "numeric"
});
const time = new Intl.DateTimeFormat("en-GB", {timeStyle: "short"});
const pounds = new Intl.NumberFormat("en-GB", {style: "currency", currency: "GBP"});
let results = null, approved = [], busy = false;
let emptyText = "Search for gigs to see up to three matches here.";

function node(tag, text, cls) {
  const item = document.createElement(tag);
  if (text !== undefined) item.textContent = text;
  if (cls) item.className = cls;
  return item;
}

function link(text, url) {
  if (!url?.startsWith("https://")) return node("span", text);
  const a = node("a", text);
  a.href = url;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  return a;
}

function button(text, action, cls, label) {
  const b = node("button", text, cls);
  b.type = "button";
  b.onclick = action;
  if (label) {
    b.title = label;
    b.setAttribute("aria-label", label);
  }
  return b;
}

function notify(text, error = false) {
  el("notice").textContent = text;
  el("notice").className = error ? "error" : "";
}

async function api(path, data) {
  const response = await fetch(path, data ? {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify(data)
  } : {cache: "no-store"});
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = Array.isArray(body.detail)
      ? body.detail.map(e => e.loc.join(".") + " " + e.msg).join(" ")
      : body.detail;
    throw new Error(detail || "Server error " + response.status + ". Check the terminal.");
  }
  return body;
}

function modal(title, message, action) {
  const dialog = el("dialog");
  el("title").textContent = title;
  el("message").textContent = message;
  el("confirm").hidden = !action;
  el("confirm").textContent = action || "";
  dialog.returnValue = "";
  return new Promise(resolve => {
    dialog.onclose = () => resolve(dialog.returnValue === "yes");
    dialog.showModal();
  });
}

function drawTags() {
  el("tags").replaceChildren(...Array.from(interests, tag =>
    button(tag + "  ×", () => {
      interests.delete(tag);
      drawTags();
      el("interest").focus();
    }, "", "Remove " + tag)
  ));
}

function addInterest() {
  const input = el("interest");
  for (const value of input.value.toLowerCase().split(",")) {
    if (value.trim()) interests.add(value.trim());
  }
  input.value = "";
  drawTags();
}

el("add").onclick = () => { addInterest(); el("interest").focus(); };
el("interest").onkeydown = event => {
  if (event.key === "Enter" || event.key === ",") {
    event.preventDefault();
    addInterest();
  }
};
for (const key of ["style", "venue"]) {
  el(key).value = localStorage.getItem("setlist." + key) || "";
  el(key).oninput = () => localStorage.setItem("setlist." + key, el(key).value);
}
el("zone").textContent = "Enter both times in " + zone + ", or leave both blank.";

function readSearch() {
  addInterest();
  if (!interests.size || interests.size > 12) throw new Error("Choose 1 to 12 interests.");
  const data = {
    location: {city: el("city").value.trim(), country_code: "GB"},
    interests: [...interests],
    budget: {max: Number(el("budget").value), currency: "GBP"},
    include_unknown_prices: el("unknown").checked,
    use_user_pref_info: el("use").checked,
    duration_minutes: Number(el("duration").value)
  };
  if (data.use_user_pref_info) {
    data.user_pref_info = {preferred_style: el("style").value, preferred_venue: el("venue").value};
  }
  if (el("travel").value) data.travel_minutes = Number(el("travel").value);
  const start = el("start").value, end = el("end").value;
  if (start || end) {
    if (!start || !end || new Date(end) <= new Date(start)) {
      throw new Error("Choose both availability times, with the end after the start.");
    }
    data.availability = [{start: new Date(start).toISOString(), end: new Date(end).toISOString()}];
  }
  return data;
}

function price(event) {
  return event.price_from == null ? "Price unknown" : "From " + pounds.format(event.price_from);
}

function table(target, rows, headings, cells, empty) {
  const area = el(target);
  if (!rows.length) {
    area.replaceChildren(node("p", empty, "empty"));
    return;
  }
  const grid = node("table");
  grid.setAttribute("aria-label", target === "results" ? "Search results" : "Approved events");
  const heading = grid.createTHead().insertRow();
  for (const name of headings) heading.append(node("th", name));
  const body = grid.createTBody();
  for (const item of rows) {
    const row = body.insertRow();
    for (const content of cells(item)) row.insertCell().append(content);
  }
  area.replaceChildren(grid);
}

function titleCell(event) {
  const box = node("div");
  const title = node("strong");
  title.append(link(event.title, event.event_url));
  box.append(title, node("small", [event.venue, event.city].filter(Boolean).join(", ")));
  return box;
}

function timeCell(event) {
  const start = new Date(event.start);
  const box = node("div", date.format(start));
  box.append(node("small", time.format(start) + " · " + zone));
  return box;
}

function remove(id) {
  results.options = results.options.filter(e => e.id !== id);
  emptyText = "Your results table is empty. Search again for more events.";
  render();
}

function resultCells(event) {
  const actions = node("div", undefined, "actions");
  const item = {event, source: results.source, search_id: results.search_id};
  actions.append(button("Approve", () => confirmEvent(item), "primary", "Approve " + event.title),
                 button("×", () => remove(event.id), "remove", "Remove " + event.title));
  return [titleCell(event), timeCell(event), price(event), actions];
}

function approvedCells(item) {
  const event = item.event;
  const state = node("div");
  if (["calendar_added", "already_in_calendar"].includes(item.status)) {
    state.append(link("Added to Google Calendar ↗", item.calendar_link));
  } else if (item.source === "Fictional demo") {
    state.textContent = "Demo · saved locally";
  } else if (Date.parse(event.start) <= Date.now()) {
    state.textContent = "Past event · sync unconfirmed";
  } else {
    state.append(node("small", "Saved locally · sync pending"),
                 button("Retry calendar", () => confirmEvent(item, true)));
  }
  const title = titleCell(event);
  if (event.event_url) title.append(link("Event details ↗", event.event_url)); else if (event.ticket_url) title.append(link("Check tickets ↗", event.ticket_url));
  if (event.event_url) title.append(node("small", item.source));
  return [title, timeCell(event), price(event), state];
}

function render() {
  const options = (results?.options || []).filter(event =>
    !approved.some(row => row.source === results.source && row.event.id === event.id));
  el("count").textContent = options.length;
  el("total").textContent = approved.length;
  table("results", options, ["Event", "When", "Price", "Actions"], resultCells, emptyText);
  table("approved", approved, ["Event", "When", "Price", "Calendar"], approvedCells,
        "Approve a gig to keep it here across searches.");
  el("credit").replaceChildren();
  if (results?.source_url) el("credit").append(link("Listings from Jazz Live UK ↗", results.source_url));
  document.querySelectorAll(".lists button, #search").forEach(b => b.disabled = busy);
  el("clear").disabled = busy || !options.length;
}

async function refresh() {
  const [settings, rows] = await Promise.all([api("/health"), api("/approved")]);
  approved = rows;
  el("source").textContent = settings.feed === "live" ? "LIVE LISTINGS   /   UK JAZZ" : "DEMO   /   FICTIONAL EVENTS";
  const enabled = settings.calendar === "google" && settings.token_present;
  el("calendar").textContent = settings.feed === "demo" ? "Demo mode · Calendar off"
    : enabled ? "Google Calendar · Configured" : "Set up Google Calendar";
}

el("calendar").onclick = () => modal("Google Calendar",
  "For automatic sync, use live listings and sign in once with python google_login.py. Start the server with FEED=live and CALENDAR=google.\n\nDemo approvals stay on this PC. For a pending live approval, use Retry calendar after setup.");

el("clear").onclick = () => {
  results = null;
  emptyText = "Results cleared. Run another search when you’re ready.";
  notify("");
  render();
};

el("filters").onsubmit = async event => {
  event.preventDefault();
  if (busy) return;
  try {
    const data = readSearch();
    busy = true;
    notify("Searching for events…");
    render();
    await refresh();
    results = await api("/search", data);
    emptyText = "No more matching events. Try changing your interests, budget or dates.";
    notify("");
  } catch (err) {
    notify(err.message + (results ? " Previous results are still shown." : ""), true);
  } finally {
    busy = false;
    render();
  }
};

async function confirmEvent(item, retry = false) {
  if (busy) return;
  const event = item.event;
  const demo = item.source === "Fictional demo";
  const action = demo ? "Save demo approval" : retry ? "Retry calendar" : "Approve & add to calendar";
  const note = demo ? "This fictional event will be saved locally."
    : "This saves your approval and requests a Google Calendar entry. Ticket arrangements are separate. If sync fails, you can retry here.";
  const start = new Date(event.start).toLocaleString("en-GB");
  const end = new Date(event.end).toLocaleString("en-GB");
  const details = [event.venue, start + " · " + zone,
    (event.end_estimated ? "Estimated end " : "Ends ") + end,
    price(event), "", note].join("\n");
  if (!await modal(event.title, details, action)) return;
  busy = true;
  notify("Saving your selection…");
  render();
  try {
    const result = await api("/approve", {
      search_id: item.search_id, event_id: event.id, approved: true, write_calendar: true
    });
    const messages = {
      calendar_added: "Approved and added to Google Calendar.",
      already_in_calendar: "This event already has a calendar entry.",
      demo_preview_only: "Demo approval saved locally.",
      calendar_disabled: "Approved locally. Enable Google Calendar and retry.",
      calendar_unconfirmed: "Approved locally. Check Google Calendar and your sign-in, then retry.",
      expired_or_invalid_start: "This event has expired or has an invalid start. Search again."
    };
    notify(messages[result.status] || result.status,
      !["calendar_added","already_in_calendar","demo_preview_only"].includes(result.status));
    emptyText = "No more results in this list. Search again to see other options.";
  } catch (err) {
    notify("Check Approved events before retrying. " + err.message, true);
  } finally {
    try { await refresh(); }
    catch (err) { notify("Could not refresh approvals. Reload the page. " + err.message, true); }
    busy = false;
    render();
  }
}

drawTags();
render();
refresh().then(render).catch(err => notify(err.message, true));
