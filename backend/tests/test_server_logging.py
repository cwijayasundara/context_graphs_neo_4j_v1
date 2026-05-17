from backend.retrieval.server import _stream_event_summary


def test_stream_event_summary_reports_tool_names() -> None:
    event = {
        "event": "on_tool_start",
        "name": "semantic_search",
        "metadata": {"langgraph_node": "tools"},
    }

    assert _stream_event_summary(event) == "event=on_tool_start node=tools tool=semantic_search"


def test_stream_event_summary_reports_token_length() -> None:
    event = {
        "event": "on_chat_model_stream",
        "metadata": {"langgraph_node": "model"},
        "data": {"chunk": {"content": "hello"}},
    }

    assert _stream_event_summary(event) == "event=on_chat_model_stream node=model token_chars=5"
