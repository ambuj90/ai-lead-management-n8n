# AI Lead Management System: पूरा setup हिंदी में

Student course enquiry form भरता है। n8n देखता है कि email पहले से तो नहीं है, AI lead को **HOT / WARM / COLD** बताता है (reason और अगला step के साथ), row Google Sheet में जुड़ जाती है, और HOT lead पर team को email जा सकता है।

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

## Step 8: Workflows import करें
1. **Create workflow > ... > Import from File** में `workflows/ai-lead-management.json`।
2. **Find existing lead** और **Save lead** में Google credential चुनें, sheet URL paste करें, Sheet = **Leads**।
3. **Google Gemini Chat Model** में Gemini credential चुनें। Save करें।
4. `workflows/ai-lead-assistant-chat.json` भी import करें, **Read leads** में sheet और Gemini credential सेट करें।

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
- **Ollama (free local AI):** `docker compose --profile ollama up -d`, फिर `docker compose exec ollama ollama pull llama3.2:3b`। Ollama credential में Base URL `http://ollama:11434` डालें और Ollama node को chain के Model से जोड़ें।
- **HOT lead पर email:** Gmail node off है। Gmail credential जोड़ें, address बदलें, right-click > Activate।
- **Lead assistant:** chat में पूछें *"Aaj kitne HOT leads aaye?"*। यह सिर्फ़ sheet पढ़ता है।

## Video chapters (सुझाव)
1. Result पहले: form भरो, sheet में row आई
2. क्या बनाएँगे: 1 form, 1 duplicate check, 1 AI, 1 sheet
3. Docker Desktop install
4. docker compose से n8n चालू
5. Google Sheet + template
6. Google credential (Cloud Console)
7. Gemini key
8. Workflow import और settings
9. HOT / WARM / COLD test, duplicate test
10. AI fail हो तो REVIEW
11. Publish और Production URL
12. Lead assistant से chat
