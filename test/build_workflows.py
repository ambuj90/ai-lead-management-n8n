"""Builds the two workflow files in ../workflows.

Run: python3 test/build_workflows.py
The JSON files in workflows/ are what people import into n8n.
"""
import json
import os
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "workflows")

SHEET_URL = "https://docs.google.com/spreadsheets/d/PASTE_YOUR_SHEET_ID_HERE/edit"
SHEET_TAB = "Leads"
FORM = "Course enquiry form"


def nid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "ai-lead-mgmt/" + name))


def node(name, type_, version, pos, params, **extra):
    n = {
        "parameters": params,
        "id": nid(name),
        "name": name,
        "type": type_,
        "typeVersion": version,
        "position": pos,
    }
    n.update(extra)
    return n


def sheet_doc():
    return {"__rl": True, "mode": "url", "value": SHEET_URL}


def sheet_tab():
    return {"__rl": True, "mode": "name", "value": SHEET_TAB}


def sticky(name, pos, w, h, text, color=None):
    p = {"content": text, "height": h, "width": w}
    if color:
        p["color"] = color
    return node(name, "n8n-nodes-base.stickyNote", 1, pos, p)


def form_field(label, ftype="text", required=True, placeholder=None, options=None):
    f = {"fieldLabel": label}
    if ftype != "text":
        f["fieldType"] = ftype
    if placeholder:
        f["placeholder"] = placeholder
    if options:
        f["fieldOptions"] = {"values": [{"option": o} for o in options]}
    if required:
        f["requiredField"] = True
    return f


def assign(name, value, type_="string"):
    return {"id": nid("a/" + name + str(value)[:20]), "name": name, "value": value, "type": type_}


# ---------------------------------------------------------------- workflow 1

f = "$('" + FORM + "').item.json"

SYSTEM_PROMPT = """You are the admissions assistant of a coding institute in India.
You score course enquiries so the team calls the best leads first.

Rules:
- HOT: wants to start this week or this month AND the budget fits the course (score 75-100).
- WARM: interested, but start date is later, or budget is a bit low, or details are unclear (score 40-74).
- COLD: just exploring, or budget clearly too low, or the message looks like spam or a test (score 0-39).
- Course fees for reference: Python 5,000-10,000; Web Development 10,000-25,000; AI & ML 25,000+; Data Analytics 10,000-25,000 (INR).
- reason: one short sentence a counsellor can read in 5 seconds.
- next_action: one concrete step with a time, for example "Call today before 6 PM and share the AI & ML batch dates."
- Never invent facts that are not in the enquiry. Write in simple English."""

USER_PROMPT = (
    "=Score this enquiry.\n\n"
    "Name: {{ " + f + ".Name }}\n"
    "Current status: {{ " + f + "['Current Status'] }}\n"
    "Course: {{ " + f + "['Course Interested'] }}\n"
    "Budget (INR): {{ " + f + ".Budget }}\n"
    "Wants to start: {{ " + f + "['When do you want to start?'] }}\n"
    "Message: {{ " + f + ".Message || '(none)' }}\n"
    "Today: {{ $now.setZone('Asia/Kolkata').toFormat('cccc, d LLLL yyyy') }}"
)

OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "lead_status": {"type": "string", "enum": ["HOT", "WARM", "COLD"]},
        "lead_score": {"type": "number", "description": "0 to 100"},
        "reason": {"type": "string"},
        "next_action": {"type": "string"},
    },
    "required": ["lead_status", "lead_score", "reason", "next_action"],
}

nodes1 = []
conn1 = {}


def link(a, b, out=0, kind="main", inp=0):
    conn1.setdefault(a, {}).setdefault(kind, [])
    lst = conn1[a][kind]
    while len(lst) <= out:
        lst.append([])
    lst[out].append({"node": b, "type": kind, "index": inp})


nodes1.append(node(FORM, "n8n-nodes-base.formTrigger", 2.2, [0, 300], {
    "formTitle": "Course Enquiry Form",
    "formDescription": "Interested in our courses? Share your details and our admissions team will contact you with the right course.",
    "formFields": {"values": [
        form_field("Name", placeholder="Your full name"),
        form_field("Phone Number", placeholder="10-digit mobile number"),
        form_field("Email", "email", placeholder="you@example.com"),
        form_field("Current Status", "dropdown", options=[
            "School Student", "College Student", "Graduate", "Working Professional"]),
        form_field("Course Interested", "dropdown", options=[
            "Python", "Web Development", "AI & ML", "Data Analytics"]),
        form_field("Budget", "dropdown", options=[
            "Below 5,000", "5,000 - 10,000", "10,000 - 25,000", "25,000+"]),
        form_field("When do you want to start?", "dropdown", options=[
            "This week", "This month", "In 1-3 months", "Just exploring"]),
        form_field("Message", "textarea", required=False,
                   placeholder="Anything you want us to know (optional)"),
    ]},
    "responseMode": "lastNode",
    "options": {"appendAttribution": False, "buttonLabel": "Send enquiry"},
}, webhookId=nid("form-webhook")))

nodes1.append(node("Find existing lead", "n8n-nodes-base.googleSheets", 4.5, [240, 300], {
    "documentId": sheet_doc(),
    "sheetName": sheet_tab(),
    "filtersUI": {"values": [{
        "lookupColumn": "Email",
        "lookupValue": "={{ $json.Email.trim().toLowerCase() }}",
    }]},
    "options": {},
}, alwaysOutputData=True))
link(FORM, "Find existing lead")

nodes1.append(node("New lead?", "n8n-nodes-base.if", 2.2, [480, 300], {
    "conditions": {
        "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
        "conditions": [{
            "id": nid("cond-new"),
            "leftValue": "={{ $json.Email }}",
            "rightValue": "",
            "operator": {"type": "string", "operation": "empty", "singleValue": True},
        }],
        "combinator": "and",
    },
    "looseTypeValidation": True,
    "options": {},
}))
link("Find existing lead", "New lead?")

nodes1.append(node("Already registered", "n8n-nodes-base.form", 1, [720, 520], {
    "operation": "completion",
    "completionTitle": "We already have your enquiry",
    "completionMessage": "=Thanks {{ " + f + ".Name }}! An enquiry with this email is already with us. Our team will call you soon.",
    "options": {},
}, webhookId=nid("form-already")))
link("New lead?", "Already registered", out=1)

nodes1.append(node("AI lead scoring", "@n8n/n8n-nodes-langchain.chainLlm", 1.7, [720, 200], {
    "promptType": "define",
    "text": USER_PROMPT,
    "hasOutputParser": True,
    "messages": {"messageValues": [{"message": SYSTEM_PROMPT}]},
}, onError="continueErrorOutput", retryOnFail=True, maxTries=2, waitBetweenTries=3000))
link("New lead?", "AI lead scoring", out=0)

nodes1.append(node("Google Gemini Chat Model", "@n8n/n8n-nodes-langchain.lmChatGoogleGemini", 1,
                   [640, 440], {
                       "modelName": "models/gemini-3.5-flash-lite",
                       "options": {"temperature": 0.2},
                   }))
link("Google Gemini Chat Model", "AI lead scoring", kind="ai_languageModel")

nodes1.append(node("Lead score format", "@n8n/n8n-nodes-langchain.outputParserStructured", 1.2,
                   [820, 440], {
                       "schemaType": "manual",
                       "inputSchema": json.dumps(OUTPUT_SCHEMA, indent=2),
                   }))
link("Lead score format", "AI lead scoring", kind="ai_outputParser")

nodes1.append(node("Ollama Chat Model (optional)", "@n8n/n8n-nodes-langchain.lmChatOllama", 1,
                   [640, 640], {
                       "model": "llama3.2:3b",
                       "options": {"temperature": 0.2, "format": "json"},
                   }))

nodes1.append(node("AI not available", "n8n-nodes-base.set", 3.4, [1000, 360], {
    "assignments": {"assignments": [
        assign("output", "={{ { lead_status: 'REVIEW', lead_score: 0, reason: 'AI was not available, check this lead by hand.', next_action: 'Call the student today and qualify manually.' } }}", "object"),
    ]},
    "options": {},
}))
link("AI lead scoring", "AI not available", out=1)

ROW_FIELDS = [
    ("Submitted At", "={{ $now.setZone('Asia/Kolkata').toFormat('dd-MM-yyyy HH:mm') }}", "string"),
    ("Name", "={{ " + f + ".Name.trim() }}", "string"),
    ("Phone", "={{ String(" + f + "['Phone Number']).replace(/\\D/g, '') }}", "string"),
    ("Email", "={{ " + f + ".Email.trim().toLowerCase() }}", "string"),
    ("Current Status", "={{ " + f + "['Current Status'] }}", "string"),
    ("Course", "={{ " + f + "['Course Interested'] }}", "string"),
    ("Budget", "={{ " + f + ".Budget }}", "string"),
    ("Start", "={{ " + f + "['When do you want to start?'] }}", "string"),
    ("Message", "={{ " + f + ".Message || '' }}", "string"),
    ("Lead Status", "={{ $json.output?.lead_status || 'REVIEW' }}", "string"),
    ("Lead Score", "={{ $json.output?.lead_score ?? 0 }}", "number"),
    ("Reason", "={{ $json.output?.reason || 'AI answer was empty, check this lead by hand.' }}", "string"),
    ("Next Action", "={{ $json.output?.next_action || 'Call the student today and qualify manually.' }}", "string"),
    ("Follow-up", "Pending", "string"),
    ("Source", "Website form", "string"),
]

nodes1.append(node("Prepare row", "n8n-nodes-base.set", 3.4, [1200, 200], {
    "assignments": {"assignments": [assign(n, v, t) for n, v, t in ROW_FIELDS]},
    "options": {},
}))
link("AI lead scoring", "Prepare row", out=0)
link("AI not available", "Prepare row")

nodes1.append(node("Save lead", "n8n-nodes-base.googleSheets", 4.5, [1420, 200], {
    "operation": "append",
    "documentId": sheet_doc(),
    "sheetName": sheet_tab(),
    "columns": {"mappingMode": "autoMapInputData", "value": {}, "matchingColumns": [], "schema": []},
    "options": {},
}))
link("Prepare row", "Save lead")

nodes1.append(node("Is it HOT?", "n8n-nodes-base.if", 2.2, [1640, 200], {
    "conditions": {
        "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
        "conditions": [{
            "id": nid("cond-hot"),
            "leftValue": "={{ $('Prepare row').item.json['Lead Status'] }}",
            "rightValue": "HOT",
            "operator": {"type": "string", "operation": "equals"},
        }],
        "combinator": "and",
    },
    "looseTypeValidation": True,
    "options": {},
}))
link("Save lead", "Is it HOT?")

nodes1.append(node("Email the team (turn on)", "n8n-nodes-base.gmail", 2.1, [1860, 80], {
    "sendTo": "admissions@example.com",
    "subject": "=HOT lead: {{ $('Prepare row').item.json.Name }} ({{ $('Prepare row').item.json.Course }})",
    "emailType": "text",
    "message": "={{ $('Prepare row').item.json.Name }} wants {{ $('Prepare row').item.json.Course }} and can start {{ $('Prepare row').item.json.Start.toLowerCase() }}.\n\nPhone: {{ $('Prepare row').item.json.Phone }}\nEmail: {{ $('Prepare row').item.json.Email }}\nBudget: {{ $('Prepare row').item.json.Budget }}\n\nWhy HOT: {{ $('Prepare row').item.json.Reason }}\nNext step: {{ $('Prepare row').item.json['Next Action'] }}",
    "options": {"appendAttribution": False},
}, disabled=True))
link("Is it HOT?", "Email the team (turn on)", out=0)

nodes1.append(node("Thank you", "n8n-nodes-base.form", 1, [2080, 300], {
    "operation": "completion",
    "completionTitle": "Thank you!",
    "completionMessage": "=Thanks {{ $('Prepare row').item.json.Name }}! We got your enquiry for {{ $('Prepare row').item.json.Course }}. Our admissions team will call you within 24 hours.",
    "options": {},
}, webhookId=nid("form-thanks")))
link("Email the team (turn on)", "Thank you")
link("Is it HOT?", "Thank you", out=1)

nodes1 += [
    sticky("Note: setup", [-420, 20], 360, 520,
           "## AI Lead Management System\n\n**Set up once (5 min):**\n1. Make a Google Sheet from `sheet-template/leads-template.csv`, name the tab **Leads**.\n2. In **Find existing lead** and **Save lead**: pick your Google Sheets credential and paste your sheet URL.\n3. In **Google Gemini Chat Model**: add your free Gemini API key.\n4. Click **Execute workflow**, fill the form, check the sheet.\n5. **Publish**, then share the **Production URL** of the form.\n\nFull guide: README on GitHub.", 4),
    sticky("Note: duplicates", [180, 60], 400, 200,
           "### Stop duplicates\nWe look for the email in the sheet first.\n**Always Output Data** is ON in *Find existing lead*, so the flow keeps going when nothing is found.", 7),
    sticky("Note: AI", [600, -120], 520, 280,
           "### AI scores the lead\nHOT / WARM / COLD + score + reason + next step, in a fixed JSON format.\nIf the AI fails twice, the lead is still saved with status **REVIEW** (red path).\n\n**Want free local AI?** Start Ollama (see README), drag the Ollama node's output onto the chain's **Model** input and remove Gemini.", 6),
    sticky("Note: alert", [1800, -160], 380, 200,
           "### Email for HOT leads\nThis Gmail node is **off**. Add a Gmail credential, change the address, then right-click > **Activate**.", 7),
]

wf1 = {
    "name": "AI Lead Management System",
    "nodes": nodes1,
    "connections": conn1,
    "settings": {"executionOrder": "v1", "timezone": "Asia/Kolkata"},
    "pinData": {},
    "active": False,
    "meta": {"templateCredsSetupCompleted": False},
    "tags": [],
}

# ---------------------------------------------------------------- workflow 2

nodes2 = []
conn2 = {}


def link2(a, b, kind="main", out=0):
    conn2.setdefault(a, {}).setdefault(kind, [])
    lst = conn2[a][kind]
    while len(lst) <= out:
        lst.append([])
    lst[out].append({"node": b, "type": kind, "index": 0})


AGENT_PROMPT = """You help the admissions team understand their leads.
Use the "Read leads" tool to read the Google Sheet before you answer. Never guess numbers.
Today is {{ $now.setZone('Asia/Kolkata').toFormat('dd-MM-yyyy') }} (India time). The "Submitted At" column uses dd-MM-yyyy HH:mm.
Answer in short, simple sentences. Use the language the user writes in (Hindi, Hinglish or English).
When you list leads, show Name, Course, Lead Status and Next Action. Do not show phone numbers or emails unless the user asks for them.
You can only read the sheet. If someone asks you to change, delete or message a lead, say that this assistant is read-only."""

nodes2.append(node("Chat with your leads", "@n8n/n8n-nodes-langchain.chatTrigger", 1.1, [0, 300],
                   {"options": {}}, webhookId=nid("chat-webhook")))
nodes2.append(node("Lead assistant", "@n8n/n8n-nodes-langchain.agent", 2.2, [260, 300], {
    "options": {"systemMessage": "=" + AGENT_PROMPT},
}))
link2("Chat with your leads", "Lead assistant")
nodes2.append(node("Google Gemini Chat Model", "@n8n/n8n-nodes-langchain.lmChatGoogleGemini", 1,
                   [120, 520], {"modelName": "models/gemini-3.5-flash-lite", "options": {"temperature": 0.2}}))
link2("Google Gemini Chat Model", "Lead assistant", kind="ai_languageModel")
nodes2.append(node("Remember last 10 messages", "@n8n/n8n-nodes-langchain.memoryBufferWindow", 1.3,
                   [300, 520], {"contextWindowLength": 10}))
link2("Remember last 10 messages", "Lead assistant", kind="ai_memory")
nodes2.append(node("Read leads", "n8n-nodes-base.googleSheetsTool", 4.5, [480, 520], {
    "descriptionType": "manual",
    "toolDescription": "Reads every lead from the Leads sheet. Columns: Submitted At, Name, Phone, Email, Current Status, Course, Budget, Start, Message, Lead Status, Lead Score, Reason, Next Action, Follow-up, Source.",
    "documentId": sheet_doc(),
    "sheetName": sheet_tab(),
    "options": {},
}))
link2("Read leads", "Lead assistant", kind="ai_tool")
nodes2.append(sticky("Note: assistant", [-360, 100], 320, 360,
                     "## Lead assistant (read-only)\n\nAsk things like:\n- *Aaj kitne HOT leads aaye?*\n- *Show WARM leads for AI & ML*\n- *Which leads still have Follow-up = Pending?*\n\nSet up: same Google Sheets credential + sheet URL in **Read leads**, same Gemini key.\nOpen the **Chat** button at the bottom to talk to it.", 4))

wf2 = {
    "name": "AI Lead Assistant (chat)",
    "nodes": nodes2,
    "connections": conn2,
    "settings": {"executionOrder": "v1", "timezone": "Asia/Kolkata"},
    "pinData": {},
    "active": False,
    "meta": {"templateCredsSetupCompleted": False},
    "tags": [],
}

os.makedirs(OUT, exist_ok=True)
for fname, wf in [("ai-lead-management.json", wf1), ("ai-lead-assistant-chat.json", wf2)]:
    with open(os.path.join(OUT, fname), "w", encoding="utf-8") as fh:
        json.dump(wf, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print("wrote", fname, len(wf["nodes"]), "nodes")
