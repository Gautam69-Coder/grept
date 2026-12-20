
import path from "path";
import { fileURLToPath } from "url";
import express from "express";
import Groq from "groq-sdk";
import dotenv from "dotenv";

dotenv.config();

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const app = express();
app.use(express.json({ limit: "20kb" }));

const groq = new Groq({
  apiKey: process.env.GROQ_API_KEY
});

const MODEL =
  process.env.GROQ_MODEL || "llama-3.3-70b-versatile";

// Simple in-memory rate limiter
const requests = new Map();

app.use("/api/chat", (req, res, next) => {
  const ip = req.ip;
  const now = Date.now();
  const previous = requests.get(ip) || [];

  const recent = previous.filter(t => now - t < 60000);

  if (recent.length >= 20) {
    return res.status(429).json({
      error: "Too many requests. Try again later."
    });
  }

  recent.push(now);
  requests.set(ip, recent);
  next();
});

// Browser chat interface
app.get("/", (req, res) => {
  res.type("html").send(`
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>My Online AI</title>
<style>
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: Arial, sans-serif;
  background: #111827;
  color: white;
}
.container {
  max-width: 850px;
  margin: auto;
  height: 100vh;
  display: flex;
  flex-direction: column;
  padding: 20px;
}
header {
  padding: 18px;
  border-bottom: 1px solid #374151;
  font-size: 22px;
  font-weight: bold;
}
#messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px 0;
}
.message {
  padding: 14px;
  margin-bottom: 14px;
  border-radius: 12px;
  line-height: 1.6;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.user { background: #2563eb; margin-left: 15%; }
.ai { background: #273449; margin-right: 15%; }
form {
  display: flex;
  gap: 10px;
  padding-top: 15px;
}
input {
  flex: 1;
  min-width: 0;
  padding: 15px;
  border: 1px solid #4b5563;
  border-radius: 10px;
  background: #1f2937;
  color: white;
  font-size: 16px;
}
button {
  padding: 0 22px;
  border: 0;
  border-radius: 10px;
  background: #2563eb;
  color: white;
  cursor: pointer;
}
button:disabled { opacity: .5; }
</style>
</head>
<body>
<div class="container">
  <header>My Online Groq AI</header>
  <div id="messages">
    <div class="message ai">
      Hello! How can I help you today?
    </div>
  </div>

  <form id="chatForm">
    <input id="message"
      placeholder="Ask anything..."
      autocomplete="off" required>
    <button id="send" type="submit">Send</button>
  </form>
</div>

<script>
const form = document.getElementById("chatForm");
const input = document.getElementById("message");
const messages = document.getElementById("messages");
const send = document.getElementById("send");

const history = [];

function addMessage(text, type) {
  const div = document.createElement("div");
  div.className = "message " + type;
  div.textContent = text;
  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight;
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();

  const message = input.value.trim();
  if (!message || send.disabled) return;

  addMessage(message, "user");
  input.value = "";
  send.disabled = true;

  const loading = document.createElement("div");
  loading.className = "message ai";
  loading.textContent = "Thinking...";
  messages.appendChild(loading);

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        message,
        history
      })
    });

    const data = await response.json();
    loading.remove();

    if (!response.ok) {
      throw new Error(data.error || "Request failed");
    }

    addMessage(data.reply, "ai");

    history.push(
      { role: "user", content: message },
      { role: "assistant", content: data.reply }
    );

    if (history.length > 20) {
      history.splice(0, history.length - 20);
    }

  } catch (error) {
    loading.textContent = "Error: " + error.message;
  } finally {
    send.disabled = false;
    input.focus();
  }
});
</script>
</body>
</html>
  `);
});

// Groq AI API
app.post("/api/chat", async (req, res) => {
  try {
    const { message, history = [] } = req.body;

    if (typeof message !== "string" || !message.trim()) {
      return res.status(400).json({
        error: "Please enter a message."
      });
    }

    if (message.length > 10000 || !Array.isArray(history)) {
      return res.status(400).json({
        error: "Invalid message or history."
      });
    }

    const safeHistory = history
      .filter(item =>
        item &&
        ["user", "assistant"].includes(item.role) &&
        typeof item.content === "string"
      )
      .slice(-20);

    const completion = await groq.chat.completions.create({
      model: MODEL,
      messages: [
        {
          role: "system",
          content: "You are a Red Hat Enterprise Linux 10 (RHEL 10) terminal assistant. Reply ONLY with the exact RHEL 10 Linux command(s) needed—no explanations, no markdown formatting, and no extra text."
        },
        ...safeHistory,
        {
          role: "user",
          content: message.trim()
        }
      ],
      temperature: 0.7,
      max_tokens: 2048
    });

    res.json({
      success: true,
      reply: completion.choices[0]?.message?.content || "",
      model: MODEL
    });

  } catch (error) {
    console.error("Groq error:", error.message);

    res.status(502).json({
      success: false,
      error: "AI request failed. Please try again."
    });
  }
});

// Serve yum-installable Linux CLI RPM packages and YUM repository
app.get("/grept.rpm", (req, res) => {
  const rpmPath = path.join(__dirname, "rpm", "grept.rpm");
  res.download(rpmPath, "grept.rpm", (err) => {
    if (err && !res.headersSent) {
      res.status(404).json({ error: "RPM package not found." });
    }
  });
});

app.get("/repo.rpm", (req, res) => {
  const repoRpmPath = path.join(__dirname, "rpm", "repo.rpm");
  res.download(repoRpmPath, "repo.rpm", (err) => {
    if (err && !res.headersSent) {
      res.status(404).json({ error: "Repo RPM package not found." });
    }
  });
});

app.get("/grept.repo", (req, res) => {
  res.type("text/plain").sendFile(path.join(__dirname, "packaging", "yum", "grept.repo"));
});

app.get("/r", (req, res) => {
  res.type("text/plain").send(
    "#!/bin/sh\n" +
    "set -eu\n" +
    "curl -fsSL https://grept.onrender.com/grept.repo -o /etc/yum.repos.d/grept.repo\n" +
    "echo 'grept repo added. Now run: sudo yum install -y grept'\n"
  );
});

app.use("/yum", express.static(path.join(__dirname, "yum")));

const PORT = process.env.PORT || 3000;

app.listen(PORT, "0.0.0.0", () => {
  console.log("Online AI server running on port " + PORT);
});
