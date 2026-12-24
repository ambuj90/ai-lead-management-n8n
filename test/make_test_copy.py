"""Makes test copies of the workflows where Google Sheets is replaced by the
local mock server (HTTP Request nodes). Everything else stays the same,
including the real AI chain, parser, If nodes and form nodes.
Gemini is pointed at the mock with a test credential (host = mock).
"""
import copy
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
WF = os.path.join(HERE, "..", "workflows")
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
MOCK = "http://127.0.0.1:8787"
GEMINI_CRED = {"googlePalmApi": {"id": "testGemini01", "name": "Gemini (test mock)"}}

wf = json.load(open(os.path.join(WF, "ai-lead-management.json")))
t = copy.deepcopy(wf)
t["id"] = "testLeadFlow01"
for n in t["nodes"]:
    if n["name"] == "Find existing lead":
        n["type"] = "n8n-nodes-base.httpRequest"
        n["typeVersion"] = 4.2
        n["parameters"] = {
            "url": MOCK + "/sheet/rows",
            "sendQuery": True,
            "queryParameters": {"parameters": [{"name": "email", "value": "={{ $json.Email.trim().toLowerCase() }}"}]},
            "options": {},
        }
    elif n["name"] == "Save lead":
        n["type"] = "n8n-nodes-base.httpRequest"
        n["typeVersion"] = 4.2
        n["parameters"] = {
            "method": "POST",
            "url": MOCK + "/sheet/rows",
            "sendBody": True,
            "specifyBody": "json",
            "jsonBody": "={{ JSON.stringify($json) }}",
            "options": {},
        }
    elif n["name"] == "Google Gemini Chat Model":
        n["credentials"] = GEMINI_CRED
json.dump(t, open(os.path.join(OUT, "test-lead-flow.json"), "w"), indent=2)

wf2 = json.load(open(os.path.join(WF, "ai-lead-assistant-chat.json")))
t2 = copy.deepcopy(wf2)
t2["id"] = "testAssistant01"
for n in t2["nodes"]:
    if n["name"] == "Read leads":
        n["type"] = "@n8n/n8n-nodes-langchain.toolHttpRequest"
        n["typeVersion"] = 1.1
        n["parameters"] = {
            "toolDescription": n["parameters"]["toolDescription"],
            "url": MOCK + "/sheet/all",
        }
    elif n["name"] == "Google Gemini Chat Model":
        n["credentials"] = GEMINI_CRED
    elif n["name"] == "Chat with your leads":
        n["parameters"] = {"public": True, "options": {}}
json.dump(t2, open(os.path.join(OUT, "test-assistant.json"), "w"), indent=2)

creds = [{
    "id": "testGemini01",
    "name": "Gemini (test mock)",
    "type": "googlePalmApi",
    "data": {"host": MOCK, "apiKey": "test-key"},
}]
json.dump(creds, open(os.path.join(OUT, "test-creds.json"), "w"), indent=2)
print("test copies written")
