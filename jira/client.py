"""Jira API client - fetch issue data from Jira REST API."""

import os
import requests
from requests.auth import HTTPBasicAuth


class JiraClientError(Exception):
    """Raised when Jira API request fails."""
    pass


class JiraClient:
    """Client for interacting with Jira REST API."""

    def __init__(self):
        self.base_url = os.getenv("JIRA_BASE_URL")
        self.email = os.getenv("JIRA_EMAIL")
        self.api_token = os.getenv("JIRA_API_TOKEN")

        if not all([self.base_url, self.email, self.api_token]):
            raise JiraClientError(
                "Missing required environment variables: "
                "JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN"
            )

        # Remove trailing slash from base URL
        self.base_url = self.base_url.rstrip("/")

    def get_issue(self, issue_key: str) -> dict:
        """
        Fetch issue data from Jira.

        Args:
            issue_key: The Jira issue key (e.g., 'SO-60034')

        Returns:
            dict: Raw JSON response from Jira API

        Raises:
            JiraClientError: If the API request fails
        """
        url = f"{self.base_url}/rest/api/3/issue/{issue_key}"

        auth = HTTPBasicAuth(self.email, self.api_token)
        headers = {"Accept": "application/json"}

        response = requests.get(url, auth=auth, headers=headers)

        if response.status_code != 200:
            raise JiraClientError(
                f"Failed to fetch issue {issue_key}: "
                f"HTTP {response.status_code} - {response.text}"
            )

        return response.json()
