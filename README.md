# 🦌 DeerFlow Pro

> Your personal AI research & development powerhouse.
> Multi-manager · All research sources · Citations · Cost tracking · Android dev

---

## What This Does

DeerFlow Pro is an enhanced version of [DeerFlow](https://deerflow.tech) built specifically for you. It gives you:

| Feature | What it means |
|---|---|
| **4 Manager Models** | Claude Opus, GPT-4o, Gemini Flash, DeepSeek R1 — auto-picked or you choose |
| **Auto-routing** | Detects your task type and picks the best manager automatically |
| **5 Worker Agents** | Specialist agents for research, coding, writing, data, fact-checking |
| **10 Research Sources** | arXiv, PubMed, Semantic Scholar, NewsAPI, GDELT, Wayback Machine, Open Library, CORE, bioRxiv, SSRN |
| **Citation Generation** | Every research output gets APA, MLA, or IEEE citations automatically |
| **Cost Tracker** | See exactly what every task costs, down to the cent |
| **Visual Task Graph** | Watch agents work in real time |
| **Scheduled Tasks** | Set recurring research or reports (daily news brief, weekly AI digest, etc.) |
| **Android Dev Sandbox** | Build and test Android apps in your browser — no Android Studio install needed |
| **Email Notifications** | Get emailed when tasks complete or need your input |

---

## Setup (5 Minutes)

### Step 1 — Get Docker Desktop
Download and install from [docker.com/get-started](https://docker.com/get-started)

### Step 2 — Get Your API Keys

You need **at minimum** these two free keys:

| Service | What for | Get it |
|---|---|---|
| **Anthropic** | Claude Opus (manager) | [console.anthropic.com](https://console.anthropic.com) |
| **Tavily** | Web search (1000/month free) | [tavily.com](https://tavily.com) |

**Optional but recommended:**

| Service | What for | Get it | Cost |
|---|---|---|---|
| OpenAI | GPT-4o manager + code worker | [platform.openai.com](https://platform.openai.com) | Pay per use |
| Google AI | Gemini Flash manager | [aistudio.google.com](https://aistudio.google.com) | Free tier |
| DeepSeek | DeepSeek R1 manager + research worker | [platform.deepseek.com](https://platform.deepseek.com) | Very cheap |
| NewsAPI | News search (100/day free) | [newsapi.org](https://newsapi.org) | Free tier |
| Resend | Email notifications (3000/month free) | [resend.com](https://resend.com) | Free tier |
| PubMed API | Academic medical research | [ncbi.nlm.nih.gov](https://ncbi.nlm.nih.gov/account/) | Free |
| CORE | Open access academic papers | [core.ac.uk](https://core.ac.uk/services/api) | Free |

### Step 3 — Run Setup

**Mac/Linux:**
```bash
chmod +x setup/setup.sh
./setup/setup.sh
```

**Windows:**
```
Right-click setup\setup.sh → Run with Git Bash
```

The script will:
1. Download DeerFlow
2. Walk you through entering your API keys
3. Configure everything automatically
4. Deploy to Railway (free cloud) OR run locally

### Step 4 — Open Your DeerFlow Pro

- **Local:** [http://localhost:2026](http://localhost:2026)
- **Cloud:** Railway gives you a URL like `https://deerflow-pro-abc123.railway.app`

---

## How to Use It

### Running a Task

Just type what you want in the task box and click **Run Task**:

```
Research the latest advances in CRISPR gene editing with citations
```
→ Auto-selects Claude Opus as manager
→ Spawns DeepSeek research worker + Haiku writing worker
→ Searches arXiv, PubMed, Semantic Scholar
→ Returns report with APA citations

```
Build me an Android app for tracking daily water intake with notifications
```
→ Auto-selects GPT-4o (Copilot) as manager
→ Spawns GPT-4o code worker
→ Writes Kotlin + Compose code
→ Compiles APK in browser sandbox
→ Returns downloadable APK

```
Create a 2-week social media content calendar for a sustainable fashion brand
```
→ Auto-selects Gemini Flash as manager
→ Spawns Haiku writing worker + research worker
→ Returns content calendar with captions, hashtags, posting schedule

### Switching Managers

By default the system picks the best manager for each task. You can override:

1. Click any manager in the **left sidebar** before running
2. The badge in the top bar changes from "auto-selected" to "manual override"
3. Your choice sticks for that task only — next task goes back to auto

### Citation Styles

In the **Citations** panel, pick APA, MLA, or IEEE before running your task. All research outputs will use that format automatically.

### Scheduling Recurring Tasks

In the **Scheduled Tasks** panel → click **+ Add**:
- Name: `Daily Tech News Brief`
- Schedule: `Daily at 7:30 AM`

DeerFlow runs it automatically and emails you the results.

### Research Sources

Toggle any source on/off in the **Research Sources** panel. All are on by default.

---

## Manager Guide

| When to use | Manager | Auto-selected for |
|---|---|---|
| Researching a topic, writing reports, academic work | 🧠 Claude Opus | "research", "analyze", "write", "journal" |
| Building apps, writing code, debugging | ⚡ GPT-4o | "build", "code", "app", "android", "develop" |
| Creating content, marketing, social media | ✨ Gemini Flash | "create", "content", "blog", "social", "video" |
| Science, math, deep analysis | 🔬 DeepSeek R1 | "science", "math", "formula", "algorithm" |

---

## Cost Guide

DeerFlow Pro uses your own API keys — you pay the AI providers directly.

### Typical task costs:

| Task type | Approx cost |
|---|---|
| Simple research summary (1-2 sources) | $0.001 – $0.005 |
| Deep research report (10+ sources) | $0.02 – $0.10 |
| Android app (simple) | $0.05 – $0.20 |
| Full content calendar | $0.01 – $0.05 |
| Scientific analysis (DeepSeek manager) | $0.005 – $0.03 |

### Cost-saving tips:
- Set DeepSeek as manager for research tasks (10x cheaper than Claude Opus)
- Use Gemini Flash for content tasks (nearly free)
- Turn off sources you don't need to reduce research tokens
- Check the **Cost Tracker** panel to see spend per model

---

## File Structure

```
deerflow-pro/
├── config/
│   └── config.yaml          ← All model + feature configuration
├── tools/
│   ├── manager_router.py    ← Auto-manager detection + routing
│   ├── citation_generator.py ← APA/MLA/IEEE citation generation
│   ├── cost_tracker.py      ← Token and dollar tracking
│   ├── research_sources.py  ← All 10 research source connectors
│   └── scheduler.py         ← Recurring task scheduling
├── skills/
│   └── public/
│       ├── citation/SKILL.md    ← Citation instructions for agents
│       └── android-dev/SKILL.md ← Android development instructions
├── notifications/
│   └── email_notifier.py    ← Resend email notifications
├── frontend/
│   └── dashboard.html       ← The UI you use every day
└── setup/
    └── setup.sh             ← One-click setup script
```

---

## Troubleshooting

**"No manager auto-selected"**
→ Task description may be too short or generic. Add more detail, or manually select a manager.

**"API key error"**
→ Check your `.env` file. Make sure keys have no extra spaces.

**"Research sources returning errors"**
→ Some sources (NewsAPI, CORE) require free registration. Check the key setup in `.env`.

**Android emulator not loading**
→ Visit `http://localhost:6080` directly. May take 60 seconds to start.

**High costs on a task**
→ Switch to DeepSeek R1 or Gemini Flash as manager. Use fewer sources.

---

## Getting Help

- DeerFlow GitHub: [github.com/bytedance/deer-flow](https://github.com/bytedance/deer-flow)
- Issues: [github.com/bytedance/deer-flow/issues](https://github.com/bytedance/deer-flow/issues)

---

*Built with ❤️ on top of DeerFlow 2.0 by ByteDance · MIT License*
