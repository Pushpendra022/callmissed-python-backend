from app.utils.errors import CallMissedException

def test_image_url_success(client, mock_service):
    """
    Test image generation with static URL return type.
    """
    mock_service.generate_image.return_value = {"url": "/static/media/abcdef-1234.png"}

    response = client.post(
        "/image",
        json={"prompt": "A beautiful sunset in the mountains", "response_format": "url"}
    )
    
    assert response.status_code == 200
    assert response.json() == {"url": "/static/media/abcdef-1234.png", "b64_json": None}
    mock_service.generate_image.assert_called_once_with(
        prompt="A beautiful sunset in the mountains",
        response_format="url"
    )

def test_image_base64_success(client, mock_service):
    """
    Test image generation with Base64 JSON return type.
    """
    mock_service.generate_image.return_value = {"b64_json": "data:image/png;base64,iVBORw0KGgoAAAAN..."}

    response = client.post(
        "/image",
        json={"prompt": "A small kitten playing with yarn", "response_format": "b64_json"}
    )
    
    assert response.status_code == 200
    assert response.json() == {"url": None, "b64_json": "data:image/png;base64,iVBORw0KGgoAAAAN..."}

def test_image_validation_empty_prompt(client):
    """
    Test validation failure when a request contains an empty image prompt.
    """
    response = client.post(
        "/image",
        json={"prompt": "   ", "response_format": "url"}
    )
    assert response.status_code == 400
    data = response.json()
    assert data["error"]["code"] == "validation_error"

def test_image_key_revoked_error_mapping(client, mock_service):
    """
    Test mapping of API authentication error (403).
    """
    mock_service.generate_image.side_effect = CallMissedException(
        status_code=403,
        code="invalid_api_key",
        message="Forbidden: The provided CallMissed API key is invalid or has expired."
    )

    response = client.post(
        "/image",
        json={"prompt": "Forbidden art style", "response_format": "url"}
    )
    
    assert response.status_code == 403
    data = response.json()
    assert data["error"]["code"] == "invalid_api_key"
