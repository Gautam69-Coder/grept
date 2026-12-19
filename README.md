# Online AI Terminal API (Groq + Express)

Backend-only API. No frontend is included.

## 1. Install

```bash
npm install
```

## 2. Configure secrets

Copy `.env.example` to `.env`, then set:
- `GROQ_API_KEY`: your key from https://console.groq.com/keys
- `AI_ACCESS_TOKEN`: a long private token you choose
- `GROQ_MODEL`: a model ID available to your Groq account

Never commit `.env` or share either secret.

## 3. Run locally

```bash
npm start
```

Health check (no token required):

```bash
curl http://localhost:3000/
```

Chat request:

```bash
curl -X POST http://localhost:3000/api/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_AI_ACCESS_TOKEN" \
  -d '{"message":"Explain JavaScript promises"}'
```

## 4. Deploy to Render

Create a Web Service from this repository.

- Build command: `npm install`
- Start command: `npm start`

Add `GROQ_API_KEY`, `GROQ_MODEL`, and `AI_ACCESS_TOKEN` in Render's Environment settings.
Do not add your `.env` file to GitHub.

After deployment, replace the URL in your terminal request with your Render URL.
