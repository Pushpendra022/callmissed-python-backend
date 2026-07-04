// CallMissed Frontend App Logic

document.addEventListener("DOMContentLoaded", () => {
    // DOM Elements
    const tabButtons = document.querySelectorAll(".tab-btn");
    const tabPanels = document.querySelectorAll(".tab-panel");
    const consoleLogs = document.getElementById("console-logs");
    const clearConsoleBtn = document.getElementById("clear-console");

    // Chat DOM
    const chatForm = document.getElementById("chat-form");
    const chatInput = document.getElementById("chat-input");
    const chatMessages = document.getElementById("chat-messages");
    const clearChatBtn = document.getElementById("clear-chat");
    const streamToggle = document.getElementById("stream-toggle");
    const chatSubmitBtn = document.getElementById("chat-submit");

    // Image DOM
    const imageForm = document.getElementById("image-form");
    const imagePrompt = document.getElementById("image-prompt");
    const imgResponseFormat = document.getElementById("img-response-format");
    const imageResultPlaceholder = document.getElementById("image-result-placeholder");
    const imageLoader = document.getElementById("image-loader");
    const imageContainer = document.getElementById("image-container");
    const generatedImg = document.getElementById("generated-img");
    const downloadBtn = document.getElementById("download-btn");
    const imgSubmitBtn = document.getElementById("image-submit");

    // Vision DOM
    const dropZone = document.getElementById("drop-zone");
    const visionFile = document.getElementById("vision-file");
    const imagePreviewWrapper = document.getElementById("image-preview-wrapper");
    const visionPreview = document.getElementById("vision-preview");
    const removeUploadBtn = document.getElementById("remove-upload");
    const visionForm = document.getElementById("vision-form");
    const visionQuestion = document.getElementById("vision-question");
    const visionUploadMode = document.getElementById("vision-upload-mode");
    const visionResultBox = document.getElementById("vision-result-box");
    const visionLoader = document.getElementById("vision-loader");
    const visionTextResult = document.getElementById("vision-text-result");

    // In-memory chat history tracker
    let chatHistory = [];
    let uploadedFile = null;

    // Helper: Logging to Console
    function logToConsole(type, message, responseCode = null, duration = null) {
        const line = document.createElement("div");
        line.className = `log-line log-${type}`;
        
        const timestamp = new Date().toLocaleTimeString();
        let logText = `[${timestamp}] `;
        
        if (responseCode !== null) {
            logText += `Status ${responseCode} | `;
        }
        if (duration !== null) {
            logText += `${duration}ms | `;
        }
        logText += message;
        
        line.innerText = logText;
        consoleLogs.appendChild(line);
        consoleLogs.scrollTop = consoleLogs.scrollHeight;
    }

    clearConsoleBtn.addEventListener("click", () => {
        consoleLogs.innerHTML = "";
        logToConsole("info", "Console logs cleared.");
    });

    // Tab Switching Logic
    tabButtons.forEach(btn => {
        btn.addEventListener("click", () => {
            tabButtons.forEach(b => b.classList.remove("active"));
            tabPanels.forEach(p => p.classList.remove("active"));

            btn.classList.add("active");
            const panelId = btn.getAttribute("data-tab");
            document.getElementById(panelId).classList.add("active");
            logToConsole("info", `Switched to ${btn.innerText.trim()} panel.`);
        });
    });

    // --- CHAT PLAYGROUND (SSE) ---

    function appendMessage(role, content) {
        const msgDiv = document.createElement("div");
        msgDiv.className = `message ${role}-msg`;
        
        const avatarDiv = document.createElement("div");
        avatarDiv.className = "avatar";
        avatarDiv.innerHTML = role === "user" ? '<i class="fa-solid fa-user"></i>' : '<i class="fa-solid fa-robot"></i>';
        
        const contentDiv = document.createElement("div");
        contentDiv.className = "msg-content";
        contentDiv.innerText = content;
        
        msgDiv.appendChild(avatarDiv);
        msgDiv.appendChild(contentDiv);
        chatMessages.appendChild(msgDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
        return contentDiv; // Return reference to content area for streaming update
    }

    clearChatBtn.addEventListener("click", () => {
        chatMessages.innerHTML = `
            <div class="message system-msg">
                <div class="avatar"><i class="fa-solid fa-terminal"></i></div>
                <div class="msg-content">Welcome to the kimi-k2.7-code chat interface. Start typing below to begin a conversation. The backend uses Server-Sent Events (SSE) for streaming text.</div>
            </div>
        `;
        chatHistory = [];
        logToConsole("info", "Chat history and layout cleared.");
    });

    chatForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const message = chatInput.value.trim();
        if (!message) return;

        appendMessage("user", message);
        chatInput.value = "";
        
        const stream = streamToggle.checked;
        chatSubmitBtn.disabled = true;
        
        // Setup placeholders for response
        const responseBubble = appendMessage("assistant", "Thinking...");
        
        const startTime = Date.now();
        logToConsole("info", `Sending POST /chat (stream=${stream}) using model kimi-k2.7-code`);

        try {
            const response = await fetch("/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    message: message,
                    history: chatHistory,
                    stream: stream
                })
            });

            const duration = Date.now() - startTime;

            if (!response.ok) {
                const errorData = await response.json();
                const errMsg = errorData.error?.message || "Unknown error occurred.";
                responseBubble.innerText = `Error: ${errMsg}`;
                responseBubble.parentElement.classList.add("log-error");
                logToConsole("error", `POST /chat failed: ${errMsg}`, response.status, duration);
                chatSubmitBtn.disabled = false;
                return;
            }

            logToConsole("success", `POST /chat connection established`, response.status, duration);

            if (stream) {
                responseBubble.innerText = ""; // Clear "Thinking..."
                const reader = response.body.getReader();
                const decoder = new TextDecoder();
                let buffer = "";

                while (true) {
                    const { value, done } = await reader.read();
                    if (done) break;

                    buffer += decoder.decode(value, { stream: true });
                    const lines = buffer.split("\n\n");
                    buffer = lines.pop(); // Keep incomplete line in buffer

                    for (const line of lines) {
                        if (line.startsWith("data: ")) {
                            try {
                                const parsed = JSON.parse(line.substring(6));
                                if (parsed.error) {
                                    responseBubble.innerText += `\n[Stream Error: ${parsed.error.message}]`;
                                    logToConsole("error", `Stream error: ${parsed.error.message}`);
                                } else if (parsed.content) {
                                    responseBubble.innerText += parsed.content;
                                    chatMessages.scrollTop = chatMessages.scrollHeight;
                                }
                            } catch (err) {
                                // Ignore json parse errors for incomplete/malformed chunks
                            }
                        }
                    }
                }
                
                // Track history
                chatHistory.push({ role: "user", content: message });
                chatHistory.push({ role: "assistant", content: responseBubble.innerText });
                logToConsole("info", `SSE stream completed successfully.`);
            } else {
                const data = await response.json();
                responseBubble.innerText = data.response;
                chatHistory.push({ role: "user", content: message });
                chatHistory.push({ role: "assistant", content: data.response });
                logToConsole("info", `Non-stream chat completion returned fully.`);
            }

        } catch (err) {
            responseBubble.innerText = `Network connection failure.`;
            logToConsole("error", `POST /chat network error: ${err.message}`);
        } finally {
            chatSubmitBtn.disabled = false;
        }
    });


    // --- IMAGE GENERATION ---

    imageForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const prompt = imagePrompt.value.trim();
        const format = imgResponseFormat.value;
        if (!prompt) return;

        // Toggle state
        imageResultPlaceholder.classList.add("hidden");
        imageContainer.classList.add("hidden");
        imageLoader.classList.remove("hidden");
        
        const spinner = imgSubmitBtn.querySelector(".spinner");
        spinner.style.display = "inline-block";
        imgSubmitBtn.disabled = true;

        const startTime = Date.now();
        logToConsole("info", `Requesting POST /image (format=${format}) with prompt: "${prompt}" using flux-2-klein-9b`);

        try {
            const response = await fetch("/image", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    prompt: prompt,
                    response_format: format
                })
            });

            const duration = Date.now() - startTime;

            if (!response.ok) {
                const errorData = await response.json();
                const errMsg = errorData.error?.message || "Unknown generation error.";
                logToConsole("error", `POST /image failed: ${errMsg}`, response.status, duration);
                
                imageResultPlaceholder.classList.remove("hidden");
                imageLoader.classList.add("hidden");
                alert(`Generation failed: ${errMsg}`);
                return;
            }

            const data = await response.json();
            logToConsole("success", `POST /image succeeded`, response.status, duration);

            imageLoader.classList.add("hidden");
            imageContainer.classList.remove("hidden");

            if (format === "url") {
                generatedImg.src = data.url;
                downloadBtn.href = data.url;
                logToConsole("info", `Rendered local cached image: ${data.url}`);
            } else {
                generatedImg.src = data.b64_json;
                downloadBtn.href = data.b64_json;
                logToConsole("info", `Rendered base64 payload response.`);
            }

        } catch (err) {
            logToConsole("error", `POST /image network failure: ${err.message}`);
            imageResultPlaceholder.classList.remove("hidden");
            imageLoader.classList.add("hidden");
        } finally {
            spinner.style.display = "none";
            imgSubmitBtn.disabled = false;
        }
    });


    // --- VISION ANALYST ---

    // Drag and Drop Zone Actions
    dropZone.addEventListener("click", () => visionFile.click());

    dropZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropZone.classList.add("drop-zone--over");
    });

    ["dragleave", "dragend"].forEach(type => {
        dropZone.addEventListener(type, () => {
            dropZone.classList.remove("drop-zone--over");
        });
    });

    dropZone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropZone.classList.remove("drop-zone--over");
        
        if (e.dataTransfer.files.length) {
            handleUploadedFile(e.dataTransfer.files[0]);
        }
    });

    visionFile.addEventListener("change", () => {
        if (visionFile.files.length) {
            handleUploadedFile(visionFile.files[0]);
        }
    });

    function handleUploadedFile(file) {
        if (!file.type.startsWith("image/")) {
            alert("Please select an image file only.");
            return;
        }
        uploadedFile = file;
        
        const reader = new FileReader();
        reader.readAsDataURL(file);
        reader.onload = () => {
            visionPreview.src = reader.result;
            dropZone.classList.add("hidden");
            imagePreviewWrapper.classList.remove("hidden");
            logToConsole("info", `Loaded image file for Vision analysis: ${file.name} (${(file.size/1024).toFixed(1)} KB)`);
        };
    }

    removeUploadBtn.addEventListener("click", () => {
        uploadedFile = null;
        visionFile.value = "";
        visionPreview.src = "";
        imagePreviewWrapper.classList.add("hidden");
        dropZone.classList.remove("hidden");
        logToConsole("info", "Removed uploaded vision image.");
    });

    visionForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const question = visionQuestion.value.trim();
        const mode = visionUploadMode.value;

        if (!uploadedFile) {
            alert("Please upload an image file first.");
            return;
        }
        if (!question) return;

        visionResultBox.classList.remove("hidden");
        visionLoader.classList.remove("hidden");
        visionTextResult.innerText = "";

        const startTime = Date.now();
        logToConsole("info", `Sending POST /vision (mode=${mode}) using model kimi-k2.7-code`);

        try {
            let response;
            if (mode === "multipart") {
                // Multipart Upload
                const formData = new FormData();
                formData.append("image", uploadedFile);
                formData.append("question", question);

                response = await fetch("/vision", {
                    method: "POST",
                    body: formData // Fetch sets content-type automatically with boundaries
                });
            } else {
                // Base64 JSON Upload
                // Must convert file to raw base64 string
                const base64Data = await new Promise((resolve) => {
                    const reader = new FileReader();
                    reader.onloadend = () => resolve(reader.result);
                    reader.readAsDataURL(uploadedFile);
                });

                response = await fetch("/vision", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        image: base64Data,
                        question: question
                    })
                });
            }

            const duration = Date.now() - startTime;
            visionLoader.classList.add("hidden");

            if (!response.ok) {
                const errorData = await response.json();
                const errMsg = errorData.error?.message || "Unknown vision error.";
                logToConsole("error", `POST /vision failed: ${errMsg}`, response.status, duration);
                visionTextResult.innerText = `Error: ${errMsg}`;
                return;
            }

            const data = await response.json();
            logToConsole("success", `POST /vision analysis complete`, response.status, duration);
            visionTextResult.innerText = data.answer;

        } catch (err) {
            visionLoader.classList.add("hidden");
            logToConsole("error", `POST /vision network failure: ${err.message}`);
            visionTextResult.innerText = `Network connection failure.`;
        }
    });
});
