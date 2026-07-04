import json
from app.utils.errors import CallMissedException

def test_chat_non_stream_success(client, mock_service):
    """
    Test successful non-streaming /chat endpoint response.
    """
    async def mock_generator(*args, **kwargs):
        yield "Hello! How can I help you write code today?"
    mock_service.chat_completion.side_effect = mock_generator

    response = client.post(
        "/chat",
        json={"message": "Hello!", "stream": False}
    )
    
    assert response.status_code == 200
    assert response.json() == {"response": "Hello! How can I help you write code today?"}
    mock_service.chat_completion.assert_called_once_with(
        message="Hello!",
        history=[],
        stream=False
    )

def test_chat_stream_success(client, mock_service):
    """
    Test successful streaming /chat response using Server-Sent Events (SSE).
    """
    async def mock_generator(*args, **kwargs):
        yield "def "
        yield "hello():"
    mock_service.chat_completion.side_effect = mock_generator

    response = client.post(
        "/chat",
        json={"message": "Write a python function", "stream": True}
    )

    assert response.status_code == 200
    assert "text/event-stream" in response.headers["content-type"]
    
    lines = response.text.strip().split("\n\n")
    assert len(lines) == 2
    assert json.loads(lines[0].replace("data: ", "")) == {"content": "def "}
    assert json.loads(lines[1].replace("data: ", "")) == {"content": "hello():"}

def test_chat_validation_error_empty_message(client):
    """
    Test validation failure when a request contains an empty or whitespace message.
    """
    response = client.post(
        "/chat",
        json={"message": "   ", "stream": False}
    )
    assert response.status_code == 400
    data = response.json()
    assert data["error"]["code"] == "validation_error"
    assert "body -> message" in data["error"]["details"][0]

def test_chat_insufficient_funds_mapping(client, mock_service):
    """
    Test status code and structure mapping for 402 Insufficient Funds error.
    """
    mock_service.chat_completion.side_effect = CallMissedException(
        status_code=402,
        code="insufficient_funds",
        message="Payment Required: CallMissed API balance is insufficient to complete the request."
    )

    response = client.post(
        "/chat",
        json={"message": "Run heavy compiler model", "stream": False}
    )
    
    assert response.status_code == 402
    data = response.json()
    assert data["error"]["code"] == "insufficient_funds"
    assert "balance is insufficient" in data["error"]["message"]
