"""Parser for Jira ADF (Atlassian Document Format) content."""

from typing import Optional


class ParsedIssue:
    """Normalized Jira issue data."""

    def __init__(self):
        self.key: str = ""
        self.summary: str = ""
        self.description: str = ""
        self.issue_type: str = ""
        self.status: str = ""
        self.priority: str = ""
        self.assignee: str = ""
        self.reporter: str = ""
        self.comments: list[dict] = []  # [{"author": str, "body": str}]
        self.attachments: list[dict] = []  # [{"filename": str, "url": str}]
        self.labels: list[str] = []
        self.created: str = ""
        self.updated: str = ""


def parse_adf_to_text(adf_node: Optional[dict]) -> str:
    """
    Convert Jira ADF (Atlassian Document Format) to plain text.

    Args:
        adf_node: ADF document node (can be None)

    Returns:
        Plain text representation of the ADF content
    """
    if adf_node is None:
        return ""

    if isinstance(adf_node, str):
        return adf_node

    node_type = adf_node.get("type", "")
    content = adf_node.get("content", [])
    text = adf_node.get("text", "")

    # Text node
    if node_type == "text":
        return text

    # Paragraph
    if node_type == "paragraph":
        paragraph_text = "".join(parse_adf_to_text(child) for child in content)
        return paragraph_text + "\n"

    # Heading
    if node_type == "heading":
        level = adf_node.get("attrs", {}).get("level", 1)
        heading_text = "".join(parse_adf_to_text(child) for child in content)
        return "#" * level + " " + heading_text + "\n"

    # Bullet list
    if node_type == "bulletList":
        items = []
        for item in content:
            item_text = parse_adf_to_text(item).strip()
            items.append(f"• {item_text}")
        return "\n".join(items) + "\n"

    # Ordered list
    if node_type == "orderedList":
        items = []
        for i, item in enumerate(content, 1):
            item_text = parse_adf_to_text(item).strip()
            items.append(f"{i}. {item_text}")
        return "\n".join(items) + "\n"

    # List item
    if node_type == "listItem":
        return "".join(parse_adf_to_text(child) for child in content)

    # Code block
    if node_type == "codeBlock":
        code_text = "".join(parse_adf_to_text(child) for child in content)
        language = adf_node.get("attrs", {}).get("language", "")
        return f"```{language}\n{code_text}\n```\n"

    # Inline code
    if node_type == "code":
        return f"`{text}`"

    # Block quote
    if node_type == "blockquote":
        quote_text = "".join(parse_adf_to_text(child) for child in content)
        lines = quote_text.strip().split("\n")
        return "\n".join(f"> {line}" for line in lines) + "\n"

    # Hard break
    if node_type == "hardBreak":
        return "\n"

    # Rule (horizontal line)
    if node_type == "rule":
        return "---\n"

    # Table
    if node_type == "table":
        rows = []
        for row in content:
            rows.append(parse_adf_to_text(row))
        return "\n".join(rows) + "\n"

    # Table row
    if node_type == "tableRow":
        cells = [parse_adf_to_text(cell).strip() for cell in content]
        return "| " + " | ".join(cells) + " |"

    # Table cell / header
    if node_type in ("tableCell", "tableHeader"):
        return "".join(parse_adf_to_text(child) for child in content)

    # Media / attachment reference
    if node_type == "media":
        return "[attachment]"

    # Mention
    if node_type == "mention":
        attrs = adf_node.get("attrs", {})
        return f"@{attrs.get('text', 'user')}"

    # Emoji
    if node_type == "emoji":
        attrs = adf_node.get("attrs", {})
        return attrs.get("shortName", "")

    # Panel (info, warning, etc.)
    if node_type == "panel":
        panel_type = adf_node.get("attrs", {}).get("panelType", "info")
        panel_text = "".join(parse_adf_to_text(child) for child in content)
        return f"[{panel_type.upper()}] {panel_text}"

    # Document root or unknown - just process children
    if content:
        return "".join(parse_adf_to_text(child) for child in content)

    return text


def parse_issue(issue_json: dict) -> ParsedIssue:
    """
    Parse raw Jira API response into normalized ParsedIssue.

    Args:
        issue_json: Raw JSON from Jira API

    Returns:
        ParsedIssue with normalized fields
    """
    parsed = ParsedIssue()
    fields = issue_json.get("fields", {})

    # Basic fields
    parsed.key = issue_json.get("key", "")
    parsed.summary = fields.get("summary", "")

    # Description (ADF format)
    parsed.description = parse_adf_to_text(fields.get("description")).strip()

    # Issue metadata
    issue_type = fields.get("issuetype", {})
    parsed.issue_type = issue_type.get("name", "") if issue_type else ""

    status = fields.get("status", {})
    parsed.status = status.get("name", "") if status else ""

    priority = fields.get("priority", {})
    parsed.priority = priority.get("name", "") if priority else ""

    # People
    assignee = fields.get("assignee", {})
    parsed.assignee = assignee.get("displayName", "Unassigned") if assignee else "Unassigned"

    reporter = fields.get("reporter", {})
    parsed.reporter = reporter.get("displayName", "Unknown") if reporter else "Unknown"

    # Labels
    parsed.labels = fields.get("labels", [])

    # Timestamps
    parsed.created = fields.get("created", "")
    parsed.updated = fields.get("updated", "")

    # Comments
    comment_data = fields.get("comment", {})
    comments_list = comment_data.get("comments", [])
    for comment in comments_list:
        author_data = comment.get("author", {})
        author = author_data.get("displayName", "Unknown") if author_data else "Unknown"
        body = parse_adf_to_text(comment.get("body")).strip()
        parsed.comments.append({"author": author, "body": body})

    # Attachments
    attachments_list = fields.get("attachment", [])
    for attachment in attachments_list:
        parsed.attachments.append({
            "filename": attachment.get("filename", ""),
            "url": attachment.get("content", "")
        })

    return parsed
