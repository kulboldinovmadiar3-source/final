# Deploy notes (Render)

## Backend (Render Web Service)
- Root Directory: `backend`
- Build Command: `pip install -r requirements.txt`
- Start Command: `gunicorn app:app --bind 0.0.0.0:$PORT`

## Frontend (static)
Edit `frontend/config.js` and set:
`window.API_BASE_URL = "https://YOUR-BACK.onrender.com";`

Then deploy `frontend/` as a static site (Render Static Site / Netlify / Vercel static).
