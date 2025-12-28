# Jira Ticket Explainer

A CLI tool that fetches Jira tickets and generates developer-focused explanations using LLM.

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment variables

Create a `.env` file in the project root:

```env
JIRA_BASE_URL=https://your-domain.atlassian.net
JIRA_EMAIL=your-email@example.com
JIRA_API_TOKEN=your-api-token
OPENAI_API_KEY=your-openai-api-key
```

**Getting your Jira API token:**
1. Go to https://id.atlassian.com/manage-profile/security/api-tokens
2. Click "Create API token"
3. Copy the token to your `.env` file

**Getting your OpenAI API key:**
1. Go to https://platform.openai.com/api-keys
2. Create a new API key
3. Copy the key to your `.env` file

## Usage

### Web UI (Gradio)

```bash
python app.py
```

Open http://localhost:7860 in your browser to:
1. Enter a Jira ticket ID or URL
2. Get a developer-focused summary
3. Chat interactively about the ticket

### CLI

```bash
# Default mode - Get a concise developer summary
python jira_explain.py SO-60034

# Interactive chat mode - Ask follow-up questions
python jira_explain.py SO-60034 --chat

# Using Jira URL
python jira_explain.py https://company.atlassian.net/browse/SO-60034

# Raw mode - Print prompt without LLM (for debugging)
python jira_explain.py SO-60034 --raw

# Metadata only - Quick info without LLM
python jira_explain.py SO-60034 --summary-only
```

## Output

### Default Mode
The tool outputs a concise developer summary:
- **What it wants** - Core requirements in 1-3 bullet points
- **What to do** - Concrete implementation tasks
- **Out of scope / noise** - What to ignore
- **Risks / unclear** - Missing info or blockers

### Chat Mode
After showing the summary, enter interactive Q&A:
```
> what exactly should I implement?
> what should I NOT touch?
> why was only X hours approved?
```

Type `exit` or `q` to quit chat mode.

## Project Structure

```
jira-tool/
├── app.py               # Gradio web UI
├── jira_explain.py      # CLI entry point
├── requirements.txt     # Python dependencies
├── .env                 # Environment variables (not in git)
└── jira/
    ├── __init__.py
    ├── client.py        # Jira REST API client
    ├── parser.py        # ADF to text converter
    ├── prompt.py        # Prompt builders for LLM
    └── llm.py           # OpenAI API wrapper
```

## Requirements

- Python 3.11+
- Jira Cloud account with API access
- OpenAI API key
