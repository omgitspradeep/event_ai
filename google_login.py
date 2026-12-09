"""Run once from Command Prompt before enabling real calendar writes."""
from google_auth_oauthlib.flow import InstalledAppFlow
from storage import PRIVATE
from tools.calendar_api import SCOPE

if __name__ == "__main__":
    flow = InstalledAppFlow.from_client_secrets_file(
        str(PRIVATE / "credentials.json"), [SCOPE])
    creds = flow.run_local_server(host="localhost", port=0,
                                  access_type="offline", prompt="consent")
    (PRIVATE / "token.json").write_text(creds.to_json(), encoding="utf8")
    print("Access saved. You may close this window.")
