#!/usr/bin/env python3
"""
Jira Ticket Explainer - CLI tool for developers.

Fetches a Jira ticket and generates a developer-focused explanation using LLM.

Usage:
    python jira_explain.py <issue_key_or_url>
    python jira_explain.py <issue_key_or_url> --chat

Examples:
    python jira_explain.py SO-60034
    python jira_explain.py SO-60034 --chat
    python jira_explain.py https://company.atlassian.net/browse/SO-60034
"""

import argparse
import re
import sys

from dotenv import load_dotenv

from jira.client import JiraClient, JiraClientError
from jira.parser import parse_issue
from jira.prompt import (
    SYSTEM_PROMPT,
    build_prompt,
    build_summary_prompt,
    build_ticket_context,
    build_chat_system_prompt,
    format_summary,
)
from jira.llm import LLMClient, LLMError


def extract_issue_key(input_str: str) -> str:
    """
    Extract Jira issue key from input string.

    Handles both direct issue keys and Jira URLs.

    Args:
        input_str: Issue key (e.g., 'SO-60034') or Jira URL

    Returns:
        Extracted issue key

    Raises:
        ValueError: If no valid issue key found
    """
    # Pattern for Jira issue key: PROJECT-NUMBER
    issue_key_pattern = r"[A-Z][A-Z0-9]+-\d+"

    # Try direct match first
    if re.match(f"^{issue_key_pattern}$", input_str):
        return input_str

    # Try to extract from URL
    match = re.search(issue_key_pattern, input_str)
    if match:
        return match.group()

    raise ValueError(
        f"Could not extract issue key from: {input_str}\n"
        f"Expected format: PROJECT-123 or a Jira URL"
    )


def run_chat_mode(llm: LLMClient, parsed_issue, initial_summary: str):
    """
    Run interactive chat mode for follow-up questions.

    Args:
        llm: LLMClient instance
        parsed_issue: ParsedIssue with ticket data
        initial_summary: The initial summary already shown to user
    """
    # Build system prompt with ticket context
    ticket_context = build_ticket_context(parsed_issue)
    system_prompt = build_chat_system_prompt(ticket_context)

    # Initialize conversation history with the summary
    conversation_history = [
        {"role": "assistant", "content": initial_summary}
    ]

    print("\n" + "─" * 60)
    print("Chat mode - Ask follow-up questions (type 'exit' or 'q' to quit)")
    print("─" * 60)

    while True:
        try:
            user_input = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting chat.")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit", "q"):
            print("Exiting chat.")
            break

        try:
            response = llm.chat(
                system_prompt=system_prompt,
                user_prompt=user_input,
                conversation_history=conversation_history
            )

            # Add to conversation history
            conversation_history.append({"role": "user", "content": user_input})
            conversation_history.append({"role": "assistant", "content": response})

            print(f"\n{response}")

        except LLMError as e:
            print(f"\nError: {e}", file=sys.stderr)


def main():
    """Main entry point for the CLI."""
    # Load environment variables from .env file
    load_dotenv()

    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description="Fetch and explain a Jira ticket for developers",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument(
        "issue",
        help="Jira issue key (e.g., SO-60034) or URL"
    )
    parser.add_argument(
        "--chat",
        action="store_true",
        help="Enter interactive chat mode after showing summary"
    )
    parser.add_argument(
        "--raw",
        action="store_true",
        help="Print raw prompt without LLM processing (for debugging)"
    )
    parser.add_argument(
        "--summary-only",
        action="store_true",
        help="Print only a brief metadata summary (no LLM)"
    )

    args = parser.parse_args()

    # Extract issue key
    try:
        issue_key = extract_issue_key(args.issue)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Fetch issue from Jira
    print(f"Fetching {issue_key}...", file=sys.stderr)
    try:
        client = JiraClient()
        issue_json = client.get_issue(issue_key)
    except JiraClientError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Parse the issue
    parsed_issue = parse_issue(issue_json)

    # Handle --summary-only (metadata only, no LLM)
    if args.summary_only:
        print(format_summary(parsed_issue))
        return

    # Handle --raw (debug mode)
    if args.raw:
        print(build_prompt(parsed_issue))
        return

    # Initialize LLM client
    try:
        llm = LLMClient()
    except LLMError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Generate summary using LLM
    print("Analyzing ticket...", file=sys.stderr)
    try:
        summary_prompt = build_summary_prompt(parsed_issue)
        summary = llm.chat(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=summary_prompt
        )
    except LLMError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Print header and summary
    print(f"\n{'═' * 60}")
    print(f"  {parsed_issue.key}: {parsed_issue.summary}")
    print(f"{'═' * 60}\n")
    print(summary)

    # Enter chat mode if requested
    if args.chat:
        run_chat_mode(llm, parsed_issue, summary)


if __name__ == "__main__":
    main()
