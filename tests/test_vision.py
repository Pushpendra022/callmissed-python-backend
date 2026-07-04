import io
import base64
from app.utils.errors import CallMissedException

def test_vision_json_success(client, mock_service):
    """
    Test vision endpoint with JSON payload containing base64 data.
    """
    mock_service.vision_completion.return_value = "The image represents a futuristic circuit board."

    response = client.post(
        "/vision",
        json={"image": "dGhpcyBpcyBhIGZha2UgaW1hZ2U=", "question": "Describe this image"}
    )
    
    assert response.status_code == 200
    assert response.json() == {"answer": "The image represents a futuristic circuit board."}
    mock_service.vision_completion.assert_called_once_with(
        image_base64="data:image/png;base64,dGhpcyBpcyBhIGZha2UgaW1hZ2U=",
        question="Describe this image"
    )

def test_vision_multipart_success(client, mock_service):
    """
    Test vision endpoint with Multipart Form-Data containing a binary file upload.
    """
    mock_service.vision_completion.return_value = "This is a blueprint drawing."
    
    # Create dummy file bytes
    file_bytes = b"blueprint-image-binary-mock"
    file_like = io.BytesIO(file_bytes)
    
    response = client.post(
        "/vision",
        data={"question": "Analyze this blueprint"},
        files={"image": ("blueprint.png", file_like, "image/png")}
    )

    assert response.status_code == 200
    assert response.json() == {"answer": "This is a blueprint drawing."}
    
    expected_base64 = f"data:image/png;base64,{base64.b64encode(file_bytes).decode('utf-8')}"
    mock_service.vision_completion.assert_called_once_with(
        image_base64=expected_base64,
        question="Analyze this blueprint"
    )

def test_vision_validation_missing_question(client):
    """
    Test validation failure when the question is empty.
    """
    response = client.post(
        "/vision",
        json={"image": "dGhpcyBpcyBhIGZha2UgaW1hZ2U=", "question": "   "}
    )
    assert response.status_code == 400
    data = response.json()
    assert data["error"]["code"] == "validation_error"

def test_vision_invalid_image_type_multipart(client):
    """
    Test verification failure when uploading a non-image file (e.g. text file).
    """
    file_like = io.BytesIO(b"some text content")
    response = client.post(
        "/vision",
        data={"question": "Summarize this text"},
        files={"image": ("document.txt", file_like, "text/plain")}
    )
    assert response.status_code == 400
    data = response.json()
    assert "unsupported_image_input" in data["error"]["detail"] or "unsupported_image_input" in data["error"]["message"]

def test_vision_unsupported_image_format_upstream(client, mock_service):
    """
    Test mapping of unsupported image formats from upstream (400).
    """
    mock_service.vision_completion.side_effect = CallMissedException(
        status_code=400,
        code="unsupported_image_input",
        message="Bad Request: The uploaded image format is invalid or unsupported."
    )

    response = client.post(
        "/vision",
        json={"image": "corrupt_data_base64", "question": "Read this text"}
    )
    
    assert response.status_code == 400
    data = response.json()
    assert data["error"]["code"] == "unsupported_image_input"
