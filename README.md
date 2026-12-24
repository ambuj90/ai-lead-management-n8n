# AI Lead Management System (n8n + Google Sheets + Gemini)

A student fills a course enquiry form. n8n checks that the email is new, an AI scores the lead as **HOT, WARM or COLD** with a reason and the next step, the row lands in Google Sheets, and HOT leads can email your team. A second workflow lets you chat with your leads: *"Aaj kitne HOT leads aaye?"*

Runs free on your own computer with Docker. No coding needed.

```
Course enquiry form ─► Find existing lead ─► New lead? ──no──► "We already have your enquiry"
                                                │yes
                                                ▼
                                    AI lead scoring (Gemini)  ──AI failed──► status REVIEW
                                                │                                │
                                                ▼                                │
                                           Prepare row ◄─────────────────────────┘
                                                ▼
                                            Save lead (Google Sheets)
                                                ▼
                                            Is it HOT? ──yes──► Email the team (optional)
                                                ▼
                                            "Thank you!" page
```

**What makes it more than a demo**
- **No duplicate leads.** The same email can't be saved twice (case and spaces don't matter).
- **Clean data.** Dropdowns instead of free text, phone saved as digits only, email in small letters, time in India time.
- **A lead is never lost.** If the AI is down, it retries once, then saves the lead as **REVIEW** for a human.
- **Fixed AI format.** The AI must answer with `lead_status`, `lead_score`, `reason`, `next_action`. No free-text guessing.
- **Free local AI option.** Swap Gemini for Ollama (runs on your computer, nothing leaves it).

> Video walkthrough (Hindi): coming soon on [YouTube @ambujsharma7642](https://www.youtube.com/@ambujsharma7642)

---

## What you need

| | |
|---|---|
| Computer | Windows 10/11, Mac or Linux, 8 GB RAM (16 GB if you want Ollama) |
| Docker Desktop | free, step 1 below |
| Google account | for Google Sheets |
| Gemini API key | free, from Google AI Studio (step 7) |
| Time | about 45 minutes the first time |

You install **only Docker Desktop**. n8n runs inside Docker, and you use it in your browser at `http://localhost:5678`.

---

## Step 1: Install Docker Desktop

**Windows**
1. Download Docker Desktop from [docker.com/products/docker-desktop](https://www.docker.com/products/docker-desktop/) and install it with the default options (it uses WSL 2).
2. Restart the computer if it asks.
3. Open Docker Desktop and wait until the bottom-left says **Engine running**.
4. Engine won't start? Open PowerShell **as administrator**, run `wsl --update`, then restart the computer. Also check that virtualization is on in your BIOS.

**Mac**
1. Download Docker Desktop for your chip (Apple silicon or Intel) from the same page, drag it to Applications, open it.
2. Wait for **Engine running**.

Check it works (PowerShell or Terminal):
```bash
docker --version
docker compose version
```

## Step 2: Get this project

With Git:
```bash
git clone https://github.com/ambuj90/ai-lead-management-n8n.git
cd ai-lead-management-n8n
```
Without Git: on GitHub click **Code > Download ZIP**, unzip it, and open a terminal in that folder.

## Step 3: Create your `.env` file

```bash
# Windows PowerShell
copy .env.example .env
# Mac / Linux
cp .env.example .env
```
Open `.env` in Notepad / any editor and change `N8N_ENCRYPTION_KEY` to any long random text. **Never change it later**, or n8n can't open your saved credentials.

## Step 4: Start n8n

```bash
docker compose up -d
```
The first time it downloads n8n (about 300 MB). Then open **http://localhost:5678**, create your owner account (email + password, it stays on your computer) and skip the survey.

Useful commands:
```bash
docker compose ps          # is it running?
docker compose logs -f n8n # see what n8n is doing (Ctrl+C to leave)
docker compose down        # stop (your data is kept)
```

## Step 5: Make the Google Sheet

1. Open [sheets.new](https://sheets.new). Name the file **AI Lead Management System**.
2. **File > Import > Upload** `sheet-template/leads-template.csv` > *Replace current sheet*.
3. Rename the tab at the bottom to **Leads** (exactly, capital L).
4. Select column **C (Phone)** > **Format > Number > Plain text**, so numbers stay as typed.
5. Optional: select column J and add **Format > Conditional formatting** (text is HOT = green, WARM = yellow, COLD = grey, REVIEW = red).

Want demo rows? Import `sheet-template/sample-leads.csv` instead.

## Step 6: Connect Google Sheets to n8n

n8n on your own computer needs a free Google "OAuth client". You do this once.

1. In n8n: **Overview > Create > Credential** (or the plus menu) > search **Google Sheets OAuth2 API**. Copy the **OAuth Redirect URL** it shows (`http://localhost:5678/rest/oauth2-credential/callback`).
2. Open [console.cloud.google.com](https://console.cloud.google.com/) > **New project** (any name).
3. **APIs & Services > Library**: enable **Google Sheets API** and **Google Drive API**.
4. **OAuth consent screen > Get started**: app name, your email, audience **External**, finish.
5. **Audience > Test users > Add users**: add your own Gmail. (Without this Google says "access blocked".)
6. **Credentials > Create credentials > OAuth client ID** > type **Web application** > paste the redirect URL under **Authorized redirect URIs** > Create.
7. Copy the **Client ID** and **Client Secret** into the n8n credential > **Sign in with Google** > allow.

The Client Secret is like a password: never show it in a video or screenshot. In "Testing" mode Google ends the sign-in after 7 days; just click *Sign in with Google* again when n8n says it expired.

## Step 7: Get a free Gemini API key

1. Open [aistudio.google.com/apikey](https://aistudio.google.com/apikey) > **Create API key**.
2. In n8n create a credential **Google Gemini(PaLM) Api**, paste the key, keep the host as it is, save.

Keep the key private. The free tier has daily limits, which is plenty for a demo.

## Step 8: Import the workflows

1. In n8n: **Create workflow** > the **...** menu at the top right > **Import from File** > `workflows/ai-lead-management.json`.
2. Open **Find existing lead**: choose your Google Sheets credential, set **Document** to *By URL* and paste your sheet URL, Sheet = **Leads**.
3. Do the same in **Save lead**.
4. Open **Google Gemini Chat Model**: choose your Gemini credential.
5. Save (Ctrl+S).

Repeat with `workflows/ai-lead-assistant-chat.json` (set the sheet in **Read leads** and the Gemini credential).

> After import, n8n leaves credentials empty. Open each node with a red warning and pick the right credential.

## Step 9: Test it

1. Click **Execute workflow**. The form opens in a new tab.
2. Fill it in (try *This week* + *25,000+* for a HOT lead) and submit.
3. You should see the **Thank you** page and a new row in your sheet with Lead Status, Score, Reason and Next Action.
4. Submit the **same email again**: you get *"We already have your enquiry"* and no new row.

## Step 10: Go live

1. Click **Publish** (top right).
2. Open the form node > **Production URL**. That is your real form link. The Test URL only works while you click *Execute*.
3. On `localhost` only you can open it, and only while your computer and Docker are on.

**Share it on the internet for a demo (free, no account):**
```bash
docker compose --profile tunnel up -d
docker compose logs cloudflared
```
Copy the `https://something.trycloudflare.com` address from the log, put it in `.env` as `N8N_PUBLIC_URL=https://something.trycloudflare.com/`, then run `docker compose up -d n8n`. Now the Production URL starts with that address. The address changes every time the tunnel restarts, and it opens your whole n8n, so use a strong password and stop it after the demo: `docker compose stop cloudflared`.

For a permanent link, use n8n Cloud or a small VPS with a domain.

---

## Optional extras

### Free local AI with Ollama (no API key)
```bash
docker compose --profile ollama up -d
docker compose exec ollama ollama pull llama3.2:3b
```
In n8n create an **Ollama** credential with Base URL **`http://ollama:11434`** (not localhost, because n8n runs inside Docker). In the workflow, connect **Ollama Chat Model (optional)** to the **Model** input of *AI lead scoring* and delete the Gemini connection. Small local models are slower and a bit less accurate than Gemini.

### Email the team for HOT leads
The **Email the team (turn on)** node is off. Add a Gmail credential (same Google Cloud project, also enable the **Gmail API**), change `admissions@example.com` to your address, then right-click the node > **Activate**.

### Chat with your leads
Open *AI Lead Assistant (chat)* and click **Open chat** at the bottom. Ask: *"Show WARM leads for AI & ML"*, *"Which leads are still Pending?"*. It can only read the sheet.

### Change how leads are scored
Open **AI lead scoring** and edit the system message (course fees, what counts as HOT). Change the dropdown options in the form node to your own courses.

---

## Troubleshooting

| Problem | Why | Fix |
|---|---|---|
| Docker says engine stopped | WSL or virtualization | `wsl --update` as admin, restart, enable virtualization in BIOS |
| `localhost:5678` doesn't open | n8n not started | `docker compose ps`, then `docker compose logs n8n` |
| Your sheet isn't in the list | Signed in with another Google account | Sign in with the account that owns the sheet |
| Google says "access blocked" | Your Gmail is not a test user | OAuth consent screen > Audience > add it |
| Sign-in expired after a week | Google testing mode | Open the credential, sign in again |
| Row is saved but some columns are empty | Header spelled differently | Use the exact headers from `leads-template.csv` |
| Every lead says REVIEW | Gemini key wrong or daily limit reached | Check the credential, see the error in **Executions** |
| Every lead says REVIEW and the error says *model ... is no longer available* | Google retires older Gemini models for new keys | In *Google Gemini Chat Model* pick a newer model from the list (the workflows use `gemini-3.5-flash-lite`, tested 24 Dec 2026) |
| Ollama "connection refused" | Base URL is localhost | Use `http://ollama:11434` |
| Schedule / time is wrong | Timezone | Keep `TIMEZONE=Asia/Kolkata` in `.env` |
| Shared link doesn't open | Test URL shared, or not published | Publish, share the Production URL |

## How it was tested

Tested on **n8n 2.50.20** with stand-ins for Google Sheets and the Gemini API (`test/`): HOT, WARM and COLD leads, the same email twice (different case), the AI failing (retry, then REVIEW), Indian time format, the thank-you and "already registered" pages, and the chat assistant reading the sheet. **14 of 14 checks pass.** Also run once on a real Mac (M4) with real Google Sheets and a real Gemini key on 24 Dec 2026: a HOT lead (score 95), a COLD test lead and a duplicate email all behaved as expected.

To run the tests yourself you need Node 24 and n8n 2.50.x; see `test/restart.sh` and `test/run_tests.py`.

## Project structure

```
workflows/
  ai-lead-management.json        form > duplicate check > AI score > sheet > alert > thank you
  ai-lead-assistant-chat.json    chat with your leads (read-only AI agent)
sheet-template/
  leads-template.csv             headers only
  sample-leads.csv               3 made-up leads for a demo
docker-compose.yml               n8n (+ optional Ollama and Cloudflare tunnel)
.env.example                     settings to copy into .env
docs/setup-hindi.md              same steps in Hindi
test/                            mock server and end-to-end tests
```

All names, phone numbers and emails in this repo are made up.

## License

MIT © 2026 [Ambuj Sharma](https://ambujsharma.com)
