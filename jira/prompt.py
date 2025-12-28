"""Build developer-oriented prompt from parsed Jira issue."""

from jira.parser import ParsedIssue


SYSTEM_PROMPT = """You are a senior software engineer helping a developer understand a Jira ticket.

Your job is to:
- Think like a developer who needs to implement this
- Cut through business jargon and stakeholder noise
- Focus on actionable technical requirements
- Be concise and practical

Do NOT:
- Repeat the entire ticket content back
- Include irrelevant stakeholder discussions
- Add unnecessary disclaimers or caveats
- Use corporate-speak or filler words

Keep responses terminal-friendly: short paragraphs, bullet points, no walls of text."""


def build_summary_prompt(issue: ParsedIssue) -> str:
    """
    Build a prompt for LLM to generate a developer summary.

    Args:
        issue: ParsedIssue with normalized fields

    Returns:
        User prompt for the LLM
    """
    sections = []

    # Ticket context (not shown to user, only to LLM)
    sections.append(f"TICKET: {issue.key}")
    sections.append(f"SUMMARY: {issue.summary}")
    sections.append(f"TYPE: {issue.issue_type}")
    sections.append(f"STATUS: {issue.status}")
    sections.append(f"PRIORITY: {issue.priority}")
    sections.append("")

    if issue.description:
        sections.append("DESCRIPTION:")
        sections.append(issue.description)
        sections.append("")

    if issue.comments:
        sections.append("COMMENTS:")
        for comment in issue.comments:
            sections.append(f"[{comment['author']}]: {comment['body']}")
            sections.append("")

    if issue.attachments:
        sections.append("ATTACHMENTS:")
        for att in issue.attachments:
            sections.append(f"- {att['filename']}")
        sections.append("")

    sections.append("---")
    sections.append("")
    sections.append("Analyze this ticket and provide:")
    sections.append("")
    sections.append("**What it wants** (1-3 bullet points)")
    sections.append("The core requirement in plain developer terms.")
    sections.append("")
    sections.append("**What to do** (concrete tasks)")
    sections.append("Specific implementation steps.")
    sections.append("")
    sections.append("**Out of scope / noise**")
    sections.append("Things to ignore or that are explicitly not required.")
    sections.append("")
    sections.append("**Risks / unclear**")
    sections.append("Missing info, ambiguities, or blockers.")

    return "\n".join(sections)


def build_ticket_context(issue: ParsedIssue) -> str:
    """
    Build ticket context string for chat mode.

    Args:
        issue: ParsedIssue with normalized fields

    Returns:
        Formatted ticket context for system prompt
    """
    sections = []

    sections.append(f"TICKET: {issue.key}")
    sections.append(f"SUMMARY: {issue.summary}")
    sections.append(f"TYPE: {issue.issue_type} | STATUS: {issue.status} | PRIORITY: {issue.priority}")
    sections.append("")

    if issue.description:
        sections.append("DESCRIPTION:")
        sections.append(issue.description)
        sections.append("")

    if issue.comments:
        sections.append("COMMENTS:")
        for comment in issue.comments:
            sections.append(f"[{comment['author']}]: {comment['body']}")
        sections.append("")

    if issue.attachments:
        sections.append("ATTACHMENTS: " + ", ".join(a['filename'] for a in issue.attachments))

    return "\n".join(sections)


def build_chat_system_prompt(ticket_context: str) -> str:
    """
    Build system prompt for chat mode with ticket context embedded.

    Args:
        ticket_context: Formatted ticket context string

    Returns:
        Complete system prompt for chat mode
    """
    return f"""{SYSTEM_PROMPT}

You have full context of this Jira ticket. Answer follow-up questions about it.
Keep answers focused and practical. If something isn't in the ticket, say so.

--- TICKET CONTEXT ---
{ticket_context}
--- END CONTEXT ---"""


def build_prompt(issue: ParsedIssue) -> str:
    """
    Build a developer-oriented explanation prompt from a parsed Jira issue.

    Args:
        issue: ParsedIssue with normalized fields

    Returns:
        Formatted prompt string for developer consumption
    """
    sections = []

    # Header
    sections.append(f"# {issue.key}: {issue.summary}")
    sections.append("")

    # Metadata section
    sections.append("## Ticket Metadata")
    sections.append(f"- **Type:** {issue.issue_type}")
    sections.append(f"- **Status:** {issue.status}")
    sections.append(f"- **Priority:** {issue.priority}")
    sections.append(f"- **Assignee:** {issue.assignee}")
    sections.append(f"- **Reporter:** {issue.reporter}")
    if issue.labels:
        sections.append(f"- **Labels:** {', '.join(issue.labels)}")
    sections.append("")

    # Description section
    sections.append("## Description")
    if issue.description:
        sections.append(issue.description)
    else:
        sections.append("*No description provided*")
    sections.append("")

    # Comments section
    if issue.comments:
        sections.append("## Comments")
        for i, comment in enumerate(issue.comments, 1):
            sections.append(f"### Comment {i} by {comment['author']}")
            sections.append(comment['body'])
            sections.append("")

    # Attachments section
    if issue.attachments:
        sections.append("## Attachments")
        for attachment in issue.attachments:
            sections.append(f"- [{attachment['filename']}]({attachment['url']})")
        sections.append("")

    # Developer analysis prompt
    sections.append("---")
    sections.append("")
    sections.append("## Developer Analysis Prompt")
    sections.append("")
    sections.append("Based on the ticket above, provide a developer-focused analysis:")
    sections.append("")
    sections.append("### 1. What does this ticket actually want?")
    sections.append("Summarize the core requirement in 1-2 sentences. Cut through any business jargon.")
    sections.append("")
    sections.append("### 2. What does the developer need to do?")
    sections.append("List concrete technical tasks:")
    sections.append("- Files/modules likely affected")
    sections.append("- Code changes required")
    sections.append("- Tests to write or update")
    sections.append("- Configuration changes")
    sections.append("")
    sections.append("### 3. What is noise vs real requirements?")
    sections.append("Identify:")
    sections.append("- **Essential:** Must-have requirements")
    sections.append("- **Nice-to-have:** Optional enhancements")
    sections.append("- **Noise:** Irrelevant details, stakeholder back-and-forth, or already-resolved issues")
    sections.append("")
    sections.append("### 4. Open questions and risks")
    sections.append("Flag:")
    sections.append("- Ambiguous requirements that need clarification")
    sections.append("- Missing acceptance criteria")
    sections.append("- Potential blockers or dependencies")
    sections.append("- Technical risks or concerns")
    sections.append("")

    return "\n".join(sections)


def format_summary(issue: ParsedIssue) -> str:
    """
    Format a brief summary of the issue for quick reference.

    Args:
        issue: ParsedIssue with normalized fields

    Returns:
        Brief summary string
    """
    lines = [
        f"Issue:    {issue.key}",
        f"Summary:  {issue.summary}",
        f"Type:     {issue.issue_type}",
        f"Status:   {issue.status}",
        f"Priority: {issue.priority}",
        f"Assignee: {issue.assignee}",
    ]
    return "\n".join(lines)
