# Deploying Retail Intelligence Studio

Pick ONE option. All three use the same code.

| Option | Cost | Accounts & saved datasets kept? | Best for |
|---|---|---|---|
| A. Streamlit Community Cloud | free | **No** (disk is wiped on restart) | portfolio / demo link |
| B. Render (Docker + disk) | ~USD 7+/month | yes | easy real deployment |
| C. Your own server (VPS) + Caddy | ~USD 5/month | yes | full control, automatic HTTPS |

## 0. Before any deployment
1. `python run_tests.py` shows **0 failed**.
2. The app works on your computer with the same Python packages you will deploy:
   `pip freeze | findstr /i "streamlit pandas plotly scikit"` (Linux/Mac: `grep -i`) and put those exact versions in `requirements.txt`
   (for example `streamlit==1.xx.x`), so the server installs what you tested.
3. Push the code to GitHub (see "Updating Git" in the chat guide). `.env`, `user_data/` and `secrets.toml` must NOT be pushed (the included `.gitignore` handles this).

## A. Streamlit Community Cloud (free demo)
1. Go to share.streamlit.io, sign in with GitHub -> **Create app**.
2. Repository: your repo - Branch: `main` - Main file path: `app.py` - Python version: 3.12.
3. **Advanced settings -> Secrets**, paste:
   ```toml
   RI_PUBLIC = "1"
   RI_ADMIN_USER = "your_username"
   RI_BANNER = "Demo site - sign-ups and data may be reset at any time"
   # ANTHROPIC_API_KEY = "..."   # optional
   ```
4. Deploy. Open the link, **register `your_username` first** (it becomes the admin).
Limits: the disk is temporary, so accounts/saved datasets disappear when the app restarts. Fine for a demo, not for real customers.

## B. Render (Docker + persistent disk)
1. Push to GitHub. On render.com: **New -> Blueprint** -> choose the repo (it reads `render.yaml`).
2. Enter `RI_ADMIN_USER` (and optionally `ANTHROPIC_API_KEY`) when asked. Keep the **disk** (it stores `user_data`).
3. After the first deploy open the URL and **register your admin username first**.
4. Updates: just `git push` - Render rebuilds automatically.

## C. Your own server with HTTPS (Ubuntu VPS)
```bash
# one time
curl -fsSL https://get.docker.com | sh
git clone https://github.com/SAFIN-AHMED-SANY/<your-repo>.git app && cd app
cp .env.example .env && nano .env        # set DOMAIN, RI_ADMIN_USER
# point your domain's A record to the server IP, then:
docker compose -f docker-compose.prod.yml up -d --build
```
Open `https://your-domain`, **register the admin username first**.
Update later: `git pull && docker compose -f docker-compose.prod.yml up -d --build`
Logs: `docker compose -f docker-compose.prod.yml logs -f app`

## After deployment (do these)
- [ ] Register the admin account FIRST (before sharing the link).
- [ ] Optional: set `RI_ALLOW_SIGNUP=0` once your team has registered.
- [ ] Test: upload a CSV, open Executive Dashboard, AI Assistant, Reports, sign out and sign in again, switch to বাংলা.
- [ ] Make a backup: `docker run --rm -v <project>_ri_data:/data -v "$PWD":/backup alpine tar czf /backup/user_data.tgz -C /data .`  (list volumes with `docker volume ls`)
- [ ] Never commit `.env`; if a key leaks, create a new one.

## Environment variables
| Name | Meaning |
|---|---|
| `RI_PUBLIC=1` | public server: hides technical error details, blocks links to private addresses, switches off SQL connections |
| `RI_ADMIN_USER` | the ONLY username that can become admin (register it first) |
| `RI_ALLOW_SIGNUP=0` | close new sign-ups |
| `RI_BANNER` | message shown at the top of every page |
| `ANTHROPIC_API_KEY` | optional Claude mode in the AI Assistant (costs money per question) |
| `RI_DATA_DIR` | where accounts and saved datasets are stored (default `user_data`) |
| `PORT` | set automatically by Render |

## Security notes
- Use HTTPS always (the "keep me signed in" token travels in the page address). Option A, B and C all give you HTTPS.
- Passwords are hashed, 5 wrong tries lock an account for 5 minutes. For a large public service add a proper identity provider and a database server.
- If you store real customer data you are responsible for it: add a privacy notice, take backups, and delete data when asked.
