# మొదటి నుండి సెటప్

## 1. GitHub
కొత్త **public** repo తయారు చేసి ఈ ఫైళ్లు పెట్టండి:
- `make_videos.py`
- `requirements.txt`
- `shorts.txt`
- `long.txt`
- `.github/workflows/daily.yml` (Add file > Create new file లో ఈ పూర్తి path టైప్ చేసి, daily.yml లోని text paste చేయండి)

## 2. Google (card అవసరం లేదు, "Start free" నొక్కకండి)
1. https://console.cloud.google.com/projectcreate : project తయారు చేయండి.
2. https://console.cloud.google.com/apis/library/youtube.googleapis.com : **Enable**.
3. https://console.cloud.google.com/auth/overview : app పేరు, email, User type **External**. తర్వాత Audience లో **Publish app**.
4. https://console.cloud.google.com/auth/clients : Create client > **Web application**. Redirect URI: `https://developers.google.com/oauthplayground`
5. https://developers.google.com/oauthplayground : ⚙ > "Use your own OAuth credentials" లో Client ID, Secret పెట్టండి. Scope `https://www.googleapis.com/auth/youtube.upload` > Authorize > మీ channel ఎంచుకోండి > "Exchange authorization code for tokens" > **refresh token** copy చేయండి.
   ("Google hasn't verified this app" వస్తే Advanced > Go to app.)

## 3. GitHub Secrets
Repo > Settings > Secrets and variables > Actions > New repository secret:
`YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`

## 4. Test
Actions > daily-videos > Run workflow (test టిక్ ఉంచండి).
YouTube Studio లో ఒక **private** వీడియో వస్తుంది. Voice, అక్షరాలు చూసి delete చేయండి.

## 5. మొదలుపెట్టడం
test టిక్ తీసి Run workflow. Studio లో **Scheduled** అని చూడండి.
"Private (locked)" అని వస్తే YouTube API audit form నింపాలి.
ఆ తర్వాత రోజూ రాత్రి తానే రన్ అవుతుంది.

## స్క్రిప్ట్ ఫార్మాట్
మొదటి లైన్ title, తర్వాత ప్రతి లైన్ ఒక scene, వీడియోల మధ్య ఒక లైన్‌లో `_`.
కొత్త స్క్రిప్ట్‌లు ఫైల్ **చివర** జోడించండి. అంకెలను పదాల్లో రాయండి.
