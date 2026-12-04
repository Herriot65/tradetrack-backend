"""Exercise the actual SSE transport contract to diagnose the legacy POST mocks."""
import json
from unittest.mock import patch

import httpx
import pytest

from core.coach import generate_reply
from tests.factories import JournalFactory


@pytest.mark.django_db
def test_coach_uses_streaming_transport_and_delivers_deltas(settings):
    settings.COACH_PROVIDER = "openai"
    settings.COACH_MODEL = "gpt-4.1-mini"
    settings.COACH_API_KEY = "isolated-test-key"
    journal = JournalFactory()
    requests = []
    events = []

    def provider(request):
        payload = json.loads(request.content)
        requests.append(payload)
        assert payload["stream"] is True
        chunks = [json.dumps({"choices": [{"delta": {"content": piece}}]})
                  for piece in ("Hello. ", "What would you like to work on?")]
        return httpx.Response(200, headers={"content-type": "text/event-stream"},
                              text="".join(f"data: {chunk}\n\n" for chunk in chunks) + "data: [DONE]\n\n")

    isolated_client = httpx.Client(transport=httpx.MockTransport(provider))
    with patch("core.coach.httpx.Client", return_value=isolated_client):
        result = generate_reply(journal, "Hello", {"timezone": "UTC"}, on_delta=events.append)
    assert result["output"] == "Hello. What would you like to work on?"
    assert result["evidence"] == []
    assert len(requests) == 1
    assert "".join(event["text"] for event in events if event["type"] == "delta") == result["output"]
