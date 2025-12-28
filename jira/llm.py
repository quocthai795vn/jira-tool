"""OpenAI LLM wrapper for generating ticket summaries and chat."""

import os
from openai import OpenAI


class LLMError(Exception):
    """Raised when LLM API call fails."""
    pass


class LLMClient:
    """Wrapper for OpenAI chat completions."""

    def __init__(self, model: str = "gpt-4.1-mini"):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise LLMError("Missing OPENAI_API_KEY environment variable")

        self.client = OpenAI(api_key=api_key)
        self.model = model

    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        conversation_history: list[dict] | None = None
    ) -> str:
        """
        Send a chat completion request to OpenAI.

        Args:
            system_prompt: System message defining assistant behavior
            user_prompt: Current user message
            conversation_history: Optional list of prior messages
                                  [{"role": "user"|"assistant", "content": str}]

        Returns:
            Plain text response from the model

        Raises:
            LLMError: If the API call fails
        """
        messages = [{"role": "system", "content": system_prompt}]

        # Add conversation history if provided
        if conversation_history:
            messages.extend(conversation_history)

        # Add current user message
        messages.append({"role": "user", "content": user_prompt})

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.3,  # Lower temperature for more focused responses
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            raise LLMError(f"OpenAI API error: {e}")
