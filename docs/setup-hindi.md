# AI Lead Management System: पूरा setup हिंदी में

Student course enquiry form भरता है। n8n देखता है कि email पहले से तो नहीं है, AI lead को **HOT / WARM / COLD** बताता है (reason और अगला step के साथ), row Google Sheet में जुड़ जाती है और student को thank you page दिखता है। वही email दोबारा आए तो "We already have your enquiry" दिखता है, दूसरी row नहीं बनती। यह repo YouTube वाली step-by-step video से बिल्कुल मेल खाता है: वही 8 nodes।

आपको सिर्फ़ **Docker Desktop** install करना है। n8n Docker के अंदर चलेगा और आप उसे browser में `http://localhost:5678` पर खोलेंगे।

## ज़रूरी चीज़ें
- Windows / Mac / Linux, 8 GB RAM (Ollama के लिए 16 GB)
- Google account (Sheets के लिए)
- Gemini API key (free)
- पहली बार में करीब 45 मिनट

## Step 1: Docker Desktop install करें
1. docker.com/products/docker-desktop से download करके default options से install करें। Windows पर यह WSL 2 इस्तेमाल करता है।
2. Docker Desktop खोलें, नीचे बाईं तरफ़ **Engine running** दिखने तक रुकें।
3. Engine start नहीं हो रहा? PowerShell **Run as administrator** में `wsl --update` चलाएँ, फिर restart करें।
4. Terminal में चेक करें: `docker --version` और `docker compose version`

## Step 2: Project download करें
```bash
git clone https://github.com/ambuj90/ai-lead-management-n8n.git
cd ai-lead-management-n8n
```
Git नहीं है तो GitHub पर **Code > Download ZIP**, unzip करें और उस folder में terminal खोलें।

## Step 3: `.env` file बनाएँ
- Windows: `copy .env.example .env`
- Mac: `cp .env.example .env`

`.env` में `N8N_ENCRYPTION_KEY` को कोई भी लंबा random text कर दें। **बाद में कभी न बदलें**, वरना saved credentials नहीं खुलेंगे।

## Step 4: n8n चालू करें
```bash
docker compose up -d
```
पहली बार n8n download होगा (करीब 300 MB)। फिर **http://localhost:5678** खोलें, owner account बनाएँ, survey skip करें।

## Step 5: Google Sheet बनाएँ
1. sheets.new खोलें, नाम रखें **AI Lead Management System**।
2. **File > Import > Upload** में `sheet-template/leads-template.csv` चुनें, *Replace current sheet*।
3. नीचे tab का नाम **Leads** रखें।
4. Column C (Phone) चुनकर **Format > Number > Plain text** करें।

## Step 6: Google Sheets को n8n से जोड़ें (एक बार)
1. n8n में credential बनाएँ: **Google Sheets OAuth2 API**। **OAuth Redirect URL** copy करें।
2. console.cloud.google.com पर **New project** बनाएँ।
3. **APIs & Services > Library** में **Google Sheets API** और **Google Drive API** enable करें।
4. **OAuth consent screen > Get started**: app का नाम, email, **External**।
5. **Audience > Test users** में अपना Gmail जोड़ें। इसके बिना Google "access blocked" बोलेगा।
6. **Credentials > Create credentials > OAuth client ID > Web application**, redirect URL paste करें।
7. Client ID और Client Secret n8n में डालें, **Sign in with Google** करें।

Client Secret password जैसा है, video या screenshot में कभी न दिखाएँ। Testing mode में 7 दिन बाद sign-in खत्म होता है, बस दोबारा sign in कर लें।

## Step 7: Gemini API key (free)
1. aistudio.google.com/apikey पर **Create API key**।
2. n8n में credential **Google Gemini(PaLM) Api** बनाएँ, key paste करें।

## Step 8: Workflow import करें
1. **Create workflow > ... > Import from File** में `workflows/ai-lead-management.json`।
2. **Find existing lead** और **Save lead** में Google credential चुनें, sheet URL paste करें, Sheet = **Leads**।
3. **Google Gemini Chat Model** में Gemini credential चुनें। Save करें।

खुद बनाना है, video की तरह? 8 nodes इस क्रम में: **On form submission** (8 fields) > **Find existing lead** (Google Sheets, Get row(s), Email filter, *Always Output Data* on) > **New lead?** (If: Email is empty) > **AI lead scoring** (Basic LLM Chain + Gemini Chat Model + Structured Output Parser, Retry On Fail, On Error: error output) > **Prepare row** (Edit Fields, JSON) > **Save lead** (Append row) > **Thank you**; और New lead? की false तरफ़ **Already registered**।

## Step 9: Test करें
1. **Execute workflow** दबाएँ, form नए tab में खुलेगा।
2. *This week* + *25,000+* चुनकर भरें, HOT lead बनना चाहिए।
3. Thank you page आएगा और sheet में नई row दिखेगी।
4. वही email दोबारा भेजें: *"We already have your enquiry"* आएगा, नई row नहीं बनेगी।

## Step 10: Live करें
1. **Publish** दबाएँ।
2. Form node में **Production URL** copy करें। यही असली link है।
3. Internet पर demo के लिए: `docker compose --profile tunnel up -d`, फिर `docker compose logs cloudflared` से `trycloudflare.com` वाला link लें, उसे `.env` में `N8N_PUBLIC_URL` में डालें और `docker compose up -d n8n` चलाएँ। Demo के बाद `docker compose stop cloudflared`।

## Extra
- **Ollama (free local AI):** `docker compose --profile ollama up -d`, फिर `docker compose exec ollama ollama pull llama3.2:3b`। Ollama credential में Base URL `http://ollama:11434` डालें, Ollama Chat Model node जोड़कर chain के Model से जोड़ें।
- **Scoring बदलना:** **AI lead scoring** का system message बदलें (fees, HOT किसे मानें)। Form के dropdown options अपने courses के हिसाब से बदलें।

## Video chapters
0:00 पहले result देखिए · 1:00 पूरा flow · 1:55 Docker और n8n · 2:42 Google Sheet · 2:56 Google और Gemini की key · 4:16 Form · 7:59 Find existing lead · 8:54 New lead? · 9:26 AI lead scoring · 10:52 Prepare row · 11:36 Save lead + Form endings · 13:03 Test · 14:16 Publish
