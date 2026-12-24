"""End-to-end test on a real n8n (port 5690) with the mock server (port 8787)."""
import json, re, subprocess, sys, time, urllib.request

N8N = "http://127.0.0.1:5690"
MOCK = "http://127.0.0.1:8787"
wf = json.load(open("test/out/test-lead-flow.json"))
FORM_ID = [n for n in wf["nodes"] if n["name"] == "Course enquiry form"][0]["webhookId"]
wf2 = json.load(open("test/out/test-assistant.json"))
CHAT_ID = [n for n in wf2["nodes"] if n["name"] == "Chat with your leads"][0]["webhookId"]
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def get(url):
    return opener.open(url, timeout=60).read().decode()

def state():
    return json.loads(get(MOCK + "/state"))

def submit(fields):
    args = ["curl", "-s", "--noproxy", "*", "-X", "POST", f"{N8N}/form/{FORM_ID}"]
    for i, v in enumerate(fields):
        args += ["-F", f"field-{i}={v}"]
    out = subprocess.run(args, capture_output=True, text=True).stdout
    url = json.loads(out)["formWaitingUrl"]
    for _ in range(40):
        time.sleep(1.5)
        page = get(url)
        title = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)
        if title and title.group(1).strip():
            return title.group(1).strip()
    return page[:200]

ok = 0; fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("PASS", name)
    else: fail += 1; print("FAIL", name, info)

get(MOCK + "/reset")

t = submit(["Riya Verma", "98765 43210", "Riya.Verma@Example.com ", "Graduate", "AI & ML", "25,000+", "This week", "Want weekend batch"])
s = state(); r = s["rows"][-1]
check("1 HOT lead saved", len(s["rows"]) == 1 and r["Lead Status"] == "HOT" and r["Lead Score"] == 88, r)
check("1 email lowercased, phone digits only", r["Email"] == "riya.verma@example.com" and r["Phone"] == "9876543210", r)
check("1 thank-you page", "Thank you" in t, t)
check("1 submitted at IST format", re.match(r"\d\d-\d\d-\d{4} \d\d:\d\d$", r["Submitted At"]) is not None, r["Submitted At"])

t = submit(["Riya V", "9876543210", "RIYA.VERMA@example.com", "Graduate", "AI & ML", "25,000+", "This week", ""])
s = state()
check("2 duplicate email not saved", len(s["rows"]) == 1, len(s["rows"]))
check("2 already-registered page", "already" in t.lower(), t)

calls = s["geminiCalls"]
t = submit(["Aman Gupta", "9123456780", "aman@example.com", "College Student", "Python", "5,000 - 10,000", "In 1-3 months", ""])
s = state(); r = s["rows"][-1]
check("3 WARM lead", r["Lead Status"] == "WARM" and r["Message"] == "", r)
check("2 duplicate did not call AI", calls == 1, calls)

t = submit(["Neha Singh", "9988776655", "neha@example.com", "School Student", "Web Development", "Below 5,000", "Just exploring", ""])
r = state()["rows"][-1]
check("4 COLD lead", r["Lead Status"] == "COLD", r)

before = state()["geminiCalls"]
t = submit(["FAILAI Test", "9000000000", "fail@example.com", "Graduate", "Data Analytics", "10,000 - 25,000", "This month", ""])
s = state(); r = s["rows"][-1]
check("5 AI failure still saves lead as REVIEW", r["Name"] == "FAILAI Test" and r["Lead Status"] == "REVIEW", r)
check("5 AI retried", s["geminiCalls"] - before >= 2, s["geminiCalls"] - before)
check("5 thank-you page even when AI fails", "Thank you" in t, t)
check("all: 4 rows total", len(s["rows"]) == 4, len(s["rows"]))

body = json.dumps({"action": "sendMessage", "sessionId": "s1", "chatInput": "Aaj kitne HOT leads aaye?"}).encode()
req = urllib.request.Request(f"{N8N}/webhook/{CHAT_ID}/chat", data=body, headers={"content-type": "application/json"})
ans = opener.open(req, timeout=60).read().decode()
check("6 assistant reads sheet and answers", "Riya Verma" in ans and "1 HOT" in ans, ans[:300])

print(f"\n{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
