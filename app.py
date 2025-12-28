#!/usr/bin/env python3
"""
Jira Ticket Explainer - Gradio Web UI

A simple web interface for analyzing Jira tickets and chatting about them.

Usage:
    python app.py
"""

import re
import gradio as gr
from dotenv import load_dotenv

from jira.client import JiraClient, JiraClientError
from jira.parser import parse_issue
from jira.prompt import (
    SYSTEM_PROMPT,
    build_summary_prompt,
    build_ticket_context,
    build_chat_system_prompt,
)
from jira.llm import LLMClient, LLMError

# Load environment variables
load_dotenv()


def extract_issue_key(input_str: str) -> str:
    """Extract Jira issue key from input string or URL."""
    input_str = input_str.strip()
    issue_key_pattern = r"[A-Z][A-Z0-9]+-\d+"

    if re.match(f"^{issue_key_pattern}$", input_str):
        return input_str

    match = re.search(issue_key_pattern, input_str)
    if match:
        return match.group()

    raise ValueError(f"Could not extract issue key from: {input_str}")


# --- Analyze Ticket Flow ---

def start_analysis():
    """Disable inputs and show loading state when analysis starts."""
    return (
        gr.update(interactive=False),  # ticket_input
        gr.update(interactive=False, value="Analyzing..."),  # analyze_btn
        "⏳ **Analyzing ticket... please wait**\n\nFetching from Jira and generating summary...",  # summary_output
    )


def analyze_ticket(ticket_input: str, state: dict):
    """
    Fetch and analyze a Jira ticket.

    Returns updated state, summary markdown, and cleared chat.
    """
    if not ticket_input.strip():
        return state, "**Error:** Please enter a ticket ID or URL", []

    # Extract issue key
    try:
        issue_key = extract_issue_key(ticket_input)
    except ValueError as e:
        return state, f"**Error:** {e}", []

    # Fetch from Jira
    try:
        client = JiraClient()
        issue_json = client.get_issue(issue_key)
    except JiraClientError as e:
        return state, f"**Error:** {e}", []

    # Parse issue
    parsed_issue = parse_issue(issue_json)

    # Generate LLM summary
    try:
        llm = LLMClient()
        summary_prompt = build_summary_prompt(parsed_issue)
        summary = llm.chat(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=summary_prompt
        )
    except LLMError as e:
        return state, f"**Error:** {e}", []

    # Build ticket context for chat
    ticket_context = build_ticket_context(parsed_issue)

    # Update state
    new_state = {
        "ticket_key": parsed_issue.key,
        "ticket_title": parsed_issue.summary,
        "ticket_context": ticket_context,
        "summary": summary,
        "chat_history": [],
    }

    # Format summary with header
    summary_md = f"## {parsed_issue.key}: {parsed_issue.summary}\n\n{summary}"

    return new_state, summary_md, []


def end_analysis():
    """Re-enable inputs after analysis completes."""
    return (
        gr.update(interactive=True),  # ticket_input
        gr.update(interactive=True, value="Analyze Ticket"),  # analyze_btn
    )


# --- Chat Flow ---

def start_chat(message: str, chat_history: list):
    """Disable chat inputs and show thinking indicator."""
    if not message.strip():
        return chat_history, gr.update(), gr.update()

    # Add user message and thinking indicator
    chat_history = chat_history + [
        {"role": "user", "content": message},
        {"role": "assistant", "content": "⏳ *Thinking...*"},
    ]

    return (
        chat_history,  # chatbot with thinking indicator
        gr.update(interactive=False, value=""),  # chat_input disabled and cleared
        gr.update(interactive=False, value="Thinking..."),  # send_btn disabled
    )


def chat_respond(message: str, chat_history: list, state: dict):
    """
    Handle chat messages about the analyzed ticket.

    Returns updated chat history and state.
    """
    if not message.strip():
        return chat_history, state

    # Remove the thinking indicator (last message)
    if chat_history and chat_history[-1].get("content") == "⏳ *Thinking...*":
        chat_history = chat_history[:-1]

    # Check if ticket is loaded
    if not state.get("ticket_context"):
        chat_history.append({
            "role": "assistant",
            "content": "⚠️ Please analyze a ticket first before asking questions."
        })
        return chat_history, state

    # Build system prompt with ticket context
    system_prompt = build_chat_system_prompt(state["ticket_context"])

    # Build conversation history for LLM (include the summary as first assistant message)
    # Exclude the thinking indicator from history
    llm_history = [{"role": "assistant", "content": state["summary"]}]
    for msg in chat_history:
        if msg.get("content") != "⏳ *Thinking...*":
            llm_history.append({"role": msg["role"], "content": msg["content"]})

    # Get LLM response
    try:
        llm = LLMClient()
        response = llm.chat(
            system_prompt=system_prompt,
            user_prompt=message,
            conversation_history=llm_history
        )
    except LLMError as e:
        response = f"⚠️ Error: {e}"

    # Add assistant response
    chat_history.append({"role": "assistant", "content": response})

    # Update state
    state["chat_history"] = chat_history

    return chat_history, state


def end_chat():
    """Re-enable chat inputs after response."""
    return (
        gr.update(interactive=True),  # chat_input
        gr.update(interactive=True, value="Send"),  # send_btn
    )


def clear_chat(state: dict):
    """Clear chat history but keep ticket context."""
    state["chat_history"] = []
    return [], state


# Build Gradio UI
with gr.Blocks(title="Jira Ticket Explainer") as app:
    # Session state
    session_state = gr.State({
        "ticket_key": None,
        "ticket_title": None,
        "ticket_context": None,
        "summary": None,
        "chat_history": [],
    })

    # Store the current chat message for the chain
    current_message = gr.State("")

    gr.Markdown("# Jira Ticket Explainer")
    gr.Markdown("Enter a Jira ticket ID or URL to get a developer-focused summary and ask follow-up questions.")

    # Ticket input section
    with gr.Row():
        ticket_input = gr.Textbox(
            label="Ticket ID or URL",
            placeholder="SO-60034 or https://company.atlassian.net/browse/SO-60034",
            scale=4,
        )
        analyze_btn = gr.Button("Analyze Ticket", variant="primary", scale=1)

    # Summary output
    summary_output = gr.Markdown(
        value="*Enter a ticket above and click Analyze*",
        label="Summary",
    )

    gr.Markdown("---")
    gr.Markdown("### Chat")
    gr.Markdown("Ask follow-up questions about the ticket")

    # Chat interface
    chatbot = gr.Chatbot(
        label="Q&A",
        height=400,
    )

    with gr.Row():
        chat_input = gr.Textbox(
            label="Your question",
            placeholder="What exactly should I implement?",
            scale=4,
            show_label=False,
        )
        send_btn = gr.Button("Send", variant="primary", scale=1)

    clear_btn = gr.Button("Clear Chat", variant="secondary")

    # --- Event Handlers ---

    # Analyze button click: start -> analyze -> end
    analyze_btn.click(
        fn=start_analysis,
        inputs=[],
        outputs=[ticket_input, analyze_btn, summary_output],
    ).then(
        fn=analyze_ticket,
        inputs=[ticket_input, session_state],
        outputs=[session_state, summary_output, chatbot],
    ).then(
        fn=end_analysis,
        inputs=[],
        outputs=[ticket_input, analyze_btn],
    )

    # Enter key in ticket input
    ticket_input.submit(
        fn=start_analysis,
        inputs=[],
        outputs=[ticket_input, analyze_btn, summary_output],
    ).then(
        fn=analyze_ticket,
        inputs=[ticket_input, session_state],
        outputs=[session_state, summary_output, chatbot],
    ).then(
        fn=end_analysis,
        inputs=[],
        outputs=[ticket_input, analyze_btn],
    )

    # Chat send button: start -> respond -> end
    send_btn.click(
        fn=lambda msg: msg,  # Save message before clearing
        inputs=[chat_input],
        outputs=[current_message],
    ).then(
        fn=start_chat,
        inputs=[chat_input, chatbot],
        outputs=[chatbot, chat_input, send_btn],
    ).then(
        fn=chat_respond,
        inputs=[current_message, chatbot, session_state],
        outputs=[chatbot, session_state],
    ).then(
        fn=end_chat,
        inputs=[],
        outputs=[chat_input, send_btn],
    )

    # Enter key in chat input
    chat_input.submit(
        fn=lambda msg: msg,  # Save message before clearing
        inputs=[chat_input],
        outputs=[current_message],
    ).then(
        fn=start_chat,
        inputs=[chat_input, chatbot],
        outputs=[chatbot, chat_input, send_btn],
    ).then(
        fn=chat_respond,
        inputs=[current_message, chatbot, session_state],
        outputs=[chatbot, session_state],
    ).then(
        fn=end_chat,
        inputs=[],
        outputs=[chat_input, send_btn],
    )

    # Clear chat button
    clear_btn.click(
        fn=clear_chat,
        inputs=[session_state],
        outputs=[chatbot, session_state],
    )


if __name__ == "__main__":
    app.launch(server_name="0.0.0.0", server_port=7860)
