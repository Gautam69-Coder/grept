# `grept` — Linux Terminal AI Chatbot (Groq + Express)

Web chat UI, REST API (`/api/chat`), and a `yum`-installable Linux terminal AI CLI (`grept`) hosted on Render.

---

## Linux Terminal Installation (`yum` / `dnf`)

### Option A — Register Repo Once, Then `sudo yum install -y grept` (Supports `yum update grept`)
```bash
curl -sL grept.onrender.com/r | sudo sh
sudo yum install -y grept
```

*(Or via `repo.rpm`: `sudo yum install -y https://grept.onrender.com/repo.rpm && sudo yum install -y grept`)*

### Option B — Single-Command Direct RPM Install
```bash
sudo yum install -y https://grept.onrender.com/grept.rpm
```

---

## How to Use `grept` in a Linux Terminal

### 1. Interactive Chat Mode
Run `grept` with no arguments to open an interactive session (`--ls>` is your prompt, `--s>` is the AI reply):

```bash
grept
```

```text
grept v1.0.1 — connected to https://grept.onrender.com
Type /help for commands, /clear to reset chat, or /exit to quit.

--ls> What is the difference between yum and dnf?
--s>  yum and dnf are both RPM-based package managers...

--ls> /clear
[history cleared]

--ls> /exit
```

Built-in interactive commands:
- `/help` — show commands
- `/clear` — clear conversation history
- `/history` — show number of messages stored in session history
- `/exit` (or `/quit` / `Ctrl+D`) — exit `grept`

### 2. One-Shot Question
```bash
grept "write a bash script to check disk usage"
```

### 3. Pipe Command Output or Logs
```bash
cat /var/log/messages | tail -n 30 | grept "summarize errors in these logs"
df -h | grept "is any partition running low on space?"
```

### 4. Flags & Environment Variables
- `grept --url <url>` or `GREPT_API_URL` — override backend URL (default: `https://grept.onrender.com`)
- `grept --timeout <seconds>` or `GREPT_TIMEOUT` — HTTP timeout in seconds (default: `90`)
- `grept --version` — print version
- `sudo yum remove -y grept` — uninstall via `yum`

---

## Server Development & Deployment

### 1. Install
```bash
npm install
```

### 2. Configure secrets
Copy `.env.example` to `.env`, then set:
- `GROQ_API_KEY`: your key from https://console.groq.com/keys
- `GROQ_MODEL`: a model ID available to your Groq account (defaults to `llama-3.3-70b-versatile`)

Never commit `.env` or share secrets.

### 3. Run locally
```bash
npm start
```

### 4. Rebuild `rpm/grept.rpm` (via Docker)
```bash
docker build -f Dockerfile.rpmbuild -t grept-rpmbuild .
docker run --rm -v "${PWD}:/work" grept-rpmbuild
```

### 5. Run CLI Unit Tests
```bash
python -m unittest discover -s tests -v
```
