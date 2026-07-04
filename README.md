# CallMissed FastAPI Wrapper API

A production-quality, modular Python backend API built using FastAPI that acts as a secure, validated wrapper around the **CallMissed API** (which is fully OpenAI-compatible). This project includes a premium, interactive HTML5/CSS3 frontend playground for testing chat streaming, image generation, and vision analysis.

## Features

- **Modular Directory Structure**: Separates routing, service integrations, data validation models, and custom error handlers.
- **Robust Schema Validation**: Employs Pydantic v2 schemas to sanitize and validate requests before dispatching them to upstream services.
- **Standardized Error Handling**: Captures upstream errors (e.g., 402 insufficient funds, 403 authorization failures, 429 rate limits, and unsupported image inputs) and translates them into clean, structured JSON responses without leaking API credentials or system stack traces.
- **Server-Sent Events (SSE) Chat Streaming**: Streams token-by-token responses in real-time.
- **Flexible Image Formats**: Saves generated images locally to a static serving folder to return static file paths or outputs raw Base64 data directly.
- **Unified Vision Path**: Handles both binary multipart uploads and JSON base64 encoded strings on a single `/vision` endpoint.
- **Modern Playground UI**: A dark-themed, glassmorphism playground for interacting with endpoints and monitoring network console logs in real-time.

---

## Technical Stack & Models Used

- **Framework**: Python 3.10+ & FastAPI
- **SDK**: Official `openai` Async client (custom-configured)
- **Model Routings**:
  - **Chat Completions (`POST /chat`)**: `kimi-k2.7-code` (developed by Moonshot AI)
  - **Image Generation (`POST /image`)**: `flux-2-klein-9b` (developed by Black Forest Labs)
  - **Vision Analysis (`POST /vision`)**: `kimi-k2.7-code` (multimodal vision capabilities)

---

## Directory Structure

```
d:/python fast api/
├── .env                  # Local environment file (ignored in git)
├── .env.example          # Template environment variable configurations
├── .gitignore            # Git exclusions
├── Dockerfile            # Container configuration
├── README.md             # Project documentation (this file)
├── requirements.txt      # Project runtime dependencies
├── run.py                # Main server runner script
├── app/
│   ├── __init__.py
│   ├── main.py           # App initialization, CORS, middleware, static mounting
│   ├── config.py         # Config loading & key validation
│   ├── routes/
│   │   ├── chat.py       # Exposes chat streaming (SSE) & non-streaming
│   │   ├── image.py      # Exposes image creation & local saving
│   │   └── vision.py     # Unified vision endpoint (supports form/json)
│   ├── schemas/
│   │   ├── chat.py       # Chat validation models
│   │   ├── image.py      # Image validation models
│   │   └── vision.py     # Vision validation models
│   ├── services/
│   │   └── callmissed.py # OpenAI-compatible client wrapper & exception mapping
│   └── utils/
│       └── errors.py     # Custom exceptions and global FastAPI error handlers
├── static/
│   ├── index.html        # Interactive UI playground
│   ├── css/
│   │   └── style.css     # Dark-mode styling sheet
│   ├── js/
│   │   └── app.js        # Ajax requests & stream decoder
│   └── media/            # Saved generated images (ignored except for .gitkeep)
└── tests/
    ├── conftest.py       # Pytest fixtures and mocks
    ├── test_chat.py      # Chat endpoint unit tests
    ├── test_image.py     # Image generation unit tests
    └── test_vision.py    # Vision analysis unit tests
```

---

## Installation & Setup

### Prerequisites

- Python 3.10 or higher
- Git

### Steps

1. **Clone or navigate to the repository directory**:
   ```bash
   cd "d:/python fast api"
   ```

2. **Create a virtual environment and activate it**:
   ```bash
   python -m venv venv
   # On Windows (Command Prompt)
   venv\Scripts\activate
   # On Windows (PowerShell)
   .\venv\Scripts\Activate.ps1
   # On Unix / macOS
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Environment variables**:
   Copy `.env.example` to a new file named `.env`:
   ```bash
   cp .env.example .env
   ```
   Open the `.env` file and replace the placeholder with your CallMissed API key.

5. **Start the FastAPI application**:
   ```bash
   python run.py
   ```
   The backend will bootstrap and the portal will be accessible at:
   - **Playground UI**: [http://localhost:8000/static/index.html](http://localhost:8000/static/index.html)
   - **Interactive API Docs (Swagger)**: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## Environment Variables

| Variable Name | Required | Default Value | Description |
|---|---|---|---|
| `CALLMISSED_API_KEY` | **Yes** | `None` | Your CallMissed API key, must start with `cm_` prefix. |
| `CALLMISSED_BASE_URL` | No | `https://api.callmissed.com/v1` | Base endpoint path for the CallMissed API gateway. |
| `HOST` | No | `0.0.0.0` | Host IP address to bind the FastAPI server. |
| `PORT` | No | `8000` | Port number to bind the server. |
| `DEBUG` | No | `True` | Enables hot-reloading and debug logging if set to True. |

### Obtaining a CallMissed API Key

1. Navigate to the developer portal at [developer.callmissed.com](https://docs.callmissed.com).
2. Log in or create a developer account.
3. Access your API Keys dashboard under Settings.
4. Click **Generate New Key**.
5. Copy the generated key. It will start with the prefix `cm_` (e.g., `cm_a1b2c3d4...`). Store this securely.

---

## API Documentation & Example Requests

### 1. Chat Completion (`POST /chat`)

Sends a chat query using model `kimi-k2.7-code`. Optionally streams the output token-by-token using Server-Sent Events (SSE).

**Request Body**:
- `message` (string, required): The user prompt.
- `history` (array of objects, optional): Previous messages in the format `[{"role": "user", "content": "..."}]`.
- `stream` (boolean, default: true): Yields SSE stream if true.

#### Non-Streaming Example:
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Write a python function to check if a number is prime.",
    "history": [],
    "stream": false
  }'
```

#### Streaming (SSE) Example:
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Explain binary search in one sentence.",
    "history": [],
    "stream": true
  }'
```

---

### 2. Image Generation (`POST /image`)

Generates an image from a prompt using the `flux-2-klein-9b` model.

**Request Body**:
- `prompt` (string, required): Description of the image.
- `response_format` (string, optional: `"url"` or `"b64_json"`, default: `"url"`): The output structure. If `"url"`, the image is downloaded and saved in `static/media/` and served locally.

#### Save to URL Example:
```bash
curl -X POST http://localhost:8000/image \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Cyberpunk programmer workspace, high detail, neon accents",
    "response_format": "url"
  }'
```

#### Base64 Response Example:
```bash
curl -X POST http://localhost:8000/image \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Simple geometric pattern, minimal",
    "response_format": "b64_json"
  }'
```

---

### 3. Vision Analysis (`POST /vision`)

Submits an image and questions it using `kimi-k2.7-code` vision capabilities.

#### Multipart Form-Data Example:
```bash
curl -X POST http://localhost:8000/vision \
  -F "question=What is written on the blackboard in this picture?" \
  -F "image=@/path/to/image.png"
```

#### JSON Base64 Payload Example:
```bash
curl -X POST http://localhost:8000/vision \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Describe this blueprint.",
    "image": "data:image/png;base64,iVBORw0KGgoAAA..."
  }'
```

---

## Error Response Structure

If an error is thrown, the API returns a consistent JSON payload:

```json
{
  "error": {
    "code": "insufficient_funds",
    "message": "Payment Required: CallMissed API balance is insufficient to complete the request.",
    "details": null
  }
}
```

### Upstream Error Mappings
- **402 Payment Required**: Returned if the CallMissed account lacks credits. Code: `insufficient_funds`.
- **403 Forbidden**: Returned if the API key is invalid or revoked. Code: `invalid_api_key`.
- **429 Too Many Requests**: Returned if the rate limit is exceeded. Code: `rate_limit_exceeded`.
- **400 Bad Request**: Returned if the image format is unsupported or corrupt. Code: `unsupported_image_input`.

---

## Architectural Trade-offs & Future Improvements

### Trade-offs
1. **Local Media Storage**: Saving generated images on the server filesystem (`static/media/`) is fast for a single server instance but does not scale horizontally in a multi-container cluster.
2. **Synchronous Image File Saving**: Decoding and writing files to disk uses standard blocking file operations, which momentarily blocks the async event loop thread.

### Future Improvements
1. **Cloud Blob Storage**: Integrate AWS S3 or Google Cloud Storage to upload and serve generated images, eliminating local disk dependencies.
2. **Database Conversation Persistence**: Integrate SQLAlchemy with SQLite/PostgreSQL to persist chat sessions and visual logs.
3. **API Rate Limiting**: Implement a Redis-backed rate limiter on routes using `slowapi` to protect the service.
4. **Authentication**: Secure the endpoints using OAuth2 JWT token bearer security.

---

## AI Tools Used
This project was designed, implemented, and verified using **Antigravity**, Google DeepMind's agentic coding assistant, leveraging:
- Automated system discovery
- Live PowerShell runtime execution verification
- Real-time playground UI interaction testing
