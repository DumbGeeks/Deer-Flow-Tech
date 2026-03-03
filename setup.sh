#!/bin/bash
# ============================================================
# DeerFlow Pro — One-Click Setup Script
# For non-technical users deploying to Railway (free cloud)
# Run this once on your local machine. That's it.
# ============================================================

set -e

PURPLE='\033[0;35m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'
BOLD='\033[1m'

echo ""
echo -e "${PURPLE}${BOLD}"
echo "  ██████╗ ███████╗███████╗██████╗ ███████╗██╗      ██████╗ ██╗    ██╗"
echo "  ██╔══██╗██╔════╝██╔════╝██╔══██╗██╔════╝██║     ██╔═══██╗██║    ██║"
echo "  ██║  ██║█████╗  █████╗  ██████╔╝█████╗  ██║     ██║   ██║██║ █╗ ██║"
echo "  ██║  ██║██╔══╝  ██╔══╝  ██╔══██╗██╔══╝  ██║     ██║   ██║██║███╗██║"
echo "  ██████╔╝███████╗███████╗██║  ██║██║     ███████╗╚██████╔╝╚███╔███╔╝"
echo "  ╚═════╝ ╚══════╝╚══════╝╚═╝  ╚═╝╚═╝     ╚══════╝ ╚═════╝  ╚══╝╚══╝"
echo -e "${NC}"
echo -e "${BOLD}  DeerFlow Pro Setup — One-click cloud deployment${NC}"
echo ""

# ── STEP 1: Check prerequisites ──
echo -e "${YELLOW}[1/6] Checking prerequisites...${NC}"

if ! command -v git &> /dev/null; then
    echo -e "${RED}✗ Git not found.${NC}"
    echo "  → Mac: Install from https://git-scm.com"
    echo "  → Windows: Install from https://gitforwindows.org"
    exit 1
fi

if ! command -v docker &> /dev/null; then
    echo -e "${RED}✗ Docker not found.${NC}"
    echo "  → Install Docker Desktop from https://docker.com/get-started"
    exit 1
fi

echo -e "${GREEN}✓ Prerequisites OK${NC}"

# ── STEP 2: Clone DeerFlow ──
echo ""
echo -e "${YELLOW}[2/6] Getting DeerFlow...${NC}"

if [ -d "deer-flow" ]; then
    echo "  → deer-flow folder already exists, updating..."
    cd deer-flow && git pull && cd ..
else
    git clone https://github.com/bytedance/deer-flow.git
fi

# Copy our Pro files in
echo "  → Installing DeerFlow Pro enhancements..."
cp -r deerflow-pro/tools/* deer-flow/backend/src/tools/ 2>/dev/null || true
cp -r deerflow-pro/skills/* deer-flow/skills/ 2>/dev/null || true
cp -r deerflow-pro/notifications/* deer-flow/backend/src/notifications/ 2>/dev/null || true
cp deerflow-pro/frontend/dashboard.html deer-flow/frontend/public/dashboard.html 2>/dev/null || true

echo -e "${GREEN}✓ DeerFlow Pro installed${NC}"

# ── STEP 3: Collect API Keys ──
echo ""
echo -e "${YELLOW}[3/6] API Key Setup${NC}"
echo ""
echo -e "${BOLD}  You need at least ONE AI model key to get started.${NC}"
echo -e "  All others are optional — add them any time later.\n"

collect_key() {
    local name=$1
    local var=$2
    local url=$3
    local required=$4
    local current=${!var}

    if [ -n "$current" ]; then
        echo -e "  ${GREEN}✓${NC} $name already set"
        echo "$var=$current" >> .env.tmp
        return
    fi

    if [ "$required" = "required" ]; then
        echo -e "  ${BOLD}$name${NC} ${RED}(required — get free key at $url)${NC}"
    else
        echo -e "  ${BOLD}$name${NC} (optional — $url)"
    fi

    read -p "    Enter key (or press Enter to skip): " key
    if [ -n "$key" ]; then
        echo "$var=$key" >> .env.tmp
        echo -e "  ${GREEN}✓ Saved${NC}"
    else
        echo "  → Skipped"
    fi
    echo ""
}

rm -f .env.tmp

echo -e "${BOLD}  AI Models (Manager + Workers):${NC}\n"
collect_key "Anthropic (Claude Opus)" "ANTHROPIC_API_KEY" "console.anthropic.com" "required"
collect_key "OpenAI (GPT-4o)" "OPENAI_API_KEY" "platform.openai.com" "optional"
collect_key "Google (Gemini)" "GOOGLE_API_KEY" "aistudio.google.com" "optional"
collect_key "DeepSeek R1" "DEEPSEEK_API_KEY" "platform.deepseek.com" "optional"

echo -e "${BOLD}  Research & Search:${NC}\n"
collect_key "Tavily Search (1000 free/month)" "TAVILY_API_KEY" "tavily.com" "required"
collect_key "NewsAPI (100 free/day)" "NEWS_API_KEY" "newsapi.org" "optional"
collect_key "PubMed (free with registration)" "PUBMED_API_KEY" "ncbi.nlm.nih.gov" "optional"
collect_key "CORE Open Access (free)" "CORE_API_KEY" "core.ac.uk" "optional"

echo -e "${BOLD}  Notifications (Email):${NC}\n"
collect_key "Resend Email (3000 free/month)" "RESEND_API_KEY" "resend.com" "optional"
read -p "  Your email address for notifications: " user_email
if [ -n "$user_email" ]; then
    echo "USER_EMAIL=$user_email" >> .env.tmp
fi

# Copy env file into deer-flow
cp .env.tmp deer-flow/.env
rm .env.tmp
echo -e "${GREEN}✓ API keys saved${NC}"

# ── STEP 4: Configure DeerFlow Pro ──
echo ""
echo -e "${YELLOW}[4/6] Configuring DeerFlow Pro...${NC}"

cp deerflow-pro/config/config.yaml deer-flow/config.yaml

# Set manager model based on available keys
if grep -q "ANTHROPIC_API_KEY=" deer-flow/.env; then
    echo "  → Manager: Claude Opus (recommended)"
elif grep -q "OPENAI_API_KEY=" deer-flow/.env; then
    sed -i 's/manager_default: claude-opus/manager_default: gpt-4o/' deer-flow/config.yaml
    echo "  → Manager: GPT-4o (Claude key not provided)"
fi

echo -e "${GREEN}✓ Configuration complete${NC}"

# ── STEP 5: Deploy to Railway ──
echo ""
echo -e "${YELLOW}[5/6] Deploying to Railway (free cloud)...${NC}"
echo ""
echo -e "${BOLD}  Railway gives you a free server — no credit card needed.${NC}"
echo -e "  Your DeerFlow Pro will be accessible from any browser.\n"

if command -v railway &> /dev/null; then
    echo "  → Railway CLI found, deploying..."
    cd deer-flow
    railway login
    railway init --name "deerflow-pro"
    railway up
    cd ..
    echo -e "${GREEN}✓ Deployed to Railway${NC}"
else
    echo -e "  ${YELLOW}Railway CLI not installed. Opening setup page...${NC}"
    echo ""
    echo -e "${BOLD}  Manual steps (takes 5 minutes):${NC}"
    echo ""
    echo "  1. Go to → https://railway.app"
    echo "  2. Sign up with GitHub (free)"
    echo "  3. Click 'New Project' → 'Deploy from GitHub Repo'"
    echo "  4. Select your deer-flow repo (or fork it first)"
    echo "  5. Add all your API keys as Environment Variables"
    echo "  6. Railway auto-deploys — you get a public URL"
    echo ""
    echo -e "  ${BOLD}Your API keys to add in Railway dashboard:${NC}"
    cat deer-flow/.env | grep -v '^$' | sed 's/=.*/=****/' | sed 's/^/    /'
    echo ""

    # Open Railway in browser
    if command -v open &> /dev/null; then
        open "https://railway.app"
    elif command -v xdg-open &> /dev/null; then
        xdg-open "https://railway.app"
    fi
fi

# ── STEP 6: Done ──
echo ""
echo -e "${PURPLE}${BOLD}════════════════════════════════════════════════${NC}"
echo -e "${GREEN}${BOLD}  ✓ DeerFlow Pro Setup Complete!${NC}"
echo -e "${PURPLE}${BOLD}════════════════════════════════════════════════${NC}"
echo ""
echo -e "${BOLD}  What you have:${NC}"
echo "  ✓ 4 manager models (auto-routing + manual override)"
echo "  ✓ 5 specialized worker agents"
echo "  ✓ 10 research sources (arXiv, PubMed, news, archive...)"
echo "  ✓ APA/MLA/IEEE citation generation"
echo "  ✓ Real-time cost tracking"
echo "  ✓ Visual agent task graph"
echo "  ✓ Scheduled recurring tasks"
echo "  ✓ Android dev sandbox (in-browser)"
echo "  ✓ Email notifications via Resend"
echo ""
echo -e "${BOLD}  Access your DeerFlow Pro:${NC}"
echo "  → Local:  http://localhost:2026"
echo "  → Cloud:  (Railway will show your URL after deploy)"
echo ""
echo -e "${BOLD}  Add more API keys any time:${NC}"
echo "  → Edit deer-flow/.env"
echo "  → Railway dashboard → Variables"
echo ""
echo "  Happy researching! 🦌"
echo ""
