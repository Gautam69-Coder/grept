import express from "express";
import Groq from "groq-sdk";
import dotenv from "dotenv";

dotenv.config();

const app = express();
app.use(express.json({ limit: "1mb" }));

const groq = new Groq({
  apiKey: process.env.GROQ_API_KEY,
});

const MODEL = process.env.GROQ_MODEL || "llama-3.3-70b-versatile";

// Require a bearer token for every /api route.
app.use("/api", (req, res, next) => {
  const expectedToken = process.env.AI_ACCESS_TOKEN;

  if (!expectedToken) {
    return res.status(500).json({
      success: false,
      error: "Server authentication is not configured.",
    });
  }

  if (req.get("Authorization") !== `Bearer ${expectedToken}`) {
    return res.status(401).json({
      success: false,
      error: "Unauthorized access.",
    });
  }

  next();
});

app.get("/", (_req, res) => {
  res.json({ message: "Online AI Terminal API is running." });
});

app.post("/api/chat", async (req, res) => {
  try {
    const { message, history = [] } = req.body ?? {};

    if (typeof message !== "string" || !message.trim()) {
      return res.status(400).json({
        success: false,
        error: "Please provide a non-empty message.",
      });
    }

    if (!Array.isArray(history) || history.length > 20) {
      return res.status(400).json({
        success: false,
        error: "History must be an array with at most 20 messages.",
      });
    }

    const safeHistory = history.filter(
      (item) =>
        item &&
        ["user", "assistant"].includes(item.role) &&
        typeof item.content === "string"
    );

    const completion = await groq.chat.completions.create({
      model: MODEL,
      messages: [
        {
          role: "system",
          content: "You are a helpful AI assistant. Give clear, accurate, useful answers.",
        },
        ...safeHistory,
        { role: "user", content: message.trim() },
      ],
      temperature: 0.7,
      max_tokens: 2048,
    });

    res.json({
      success: true,
      reply: completion.choices[0]?.message?.content ?? "",
      model: MODEL,
    });
  } catch (error) {
    console.error("Groq API error:", error.message);

    res.status(502).json({
      success: false,
      error: "The AI request failed. Check the server logs and Groq model/API settings.",
    });
  }
});

const port = Number(process.env.PORT) || 3000;
app.listen(port, "0.0.0.0", () => {
  console.log(`AI server listening on port ${port}`);
});
