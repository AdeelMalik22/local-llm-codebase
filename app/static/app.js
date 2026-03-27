// app/static/app.js
const uploadForm = document.getElementById("upload-form");
const chatForm = document.getElementById("chat-form");
const uploadBtn = document.getElementById("upload-btn");
const askBtn = document.getElementById("ask-btn");

const uploadResult = document.getElementById("upload-result");
const chatHistory = document.getElementById("chat-history");
const questionTextarea = document.getElementById("question");

let messageCount = 0;

function escapeHtml(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function setUploadMessage(message, isError = false) {
  const badge = isError
    ? '<span class="badge err">Error</span>'
    : '<span class="badge ok">OK</span>';
  uploadResult.innerHTML = `${badge}\n${escapeHtml(message)}`;
}

function clearChatHistory() {
  chatHistory.innerHTML = '<div class="empty-state">Chat history cleared. Ask a question to get started.</div>';
  messageCount = 0;
}

function addMessage(question, answer, sources) {
  // Remove empty state on first message
  if (messageCount === 0) {
    chatHistory.innerHTML = '';
  }

  const messageId = `msg-${messageCount}`;
  const sourcesHtml =
    sources && sources.length > 0
      ? sources
          .map(
            (src) => `
        <div class="source-item">
          <div class="source-path">${escapeHtml(src.path)}</div>
          <pre class="source-snippet">${escapeHtml(src.snippet)}</pre>
        </div>
      `
          )
          .join('')
      : '<p style="margin:0; font-size:12px; color: var(--muted);">No sources available.</p>';

  const messageHtml = `
    <div class="message" id="${messageId}">
      <div class="message-question">Q: ${escapeHtml(question)}</div>
      <div class="message-answer">
        <h4>Answer</h4>
        <div class="message-answer-text">${escapeHtml(answer || 'No answer returned.')}</div>
        <div class="message-sources">
          <div class="message-sources-label">Sources</div>
          ${sourcesHtml}
        </div>
      </div>
    </div>
  `;

  chatHistory.insertAdjacentHTML('beforeend', messageHtml);
  messageCount++;

  // Auto-scroll to bottom
  setTimeout(() => {
    chatHistory.scrollTop = chatHistory.scrollHeight;
  }, 100);
}

uploadForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  uploadBtn.disabled = true;
  setUploadMessage("Uploading and indexing...");

  const projectId = document.getElementById("project-id").value.trim();
  const fileInput = document.getElementById("zip-file");
  const file = fileInput.files?.[0];

  if (!projectId) {
    setUploadMessage("Project ID is required.", true);
    uploadBtn.disabled = false;
    return;
  }

  if (!file) {
    setUploadMessage("Please choose a ZIP file.", true);
    uploadBtn.disabled = false;
    return;
  }

  if (!file.name.toLowerCase().endsWith(".zip")) {
    setUploadMessage("Only .zip files are supported.", true);
    uploadBtn.disabled = false;
    return;
  }

  const formData = new FormData();
  formData.append("project_id", projectId);
  formData.append("file", file);

  try {
    const response = await fetch("/upload-code", {
      method: "POST",
      body: formData,
    });

    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.detail || "Upload failed");
    }

    setUploadMessage(
      `Indexed project "${data.project_id}"\n` +
        `Files: ${data.files_indexed}\n` +
        `Chunks: ${data.chunks_created}\n` +
        `Time: ${data.duration_ms} ms`
    );

    // Clear chat history on new upload
    clearChatHistory();
    questionTextarea.value = '';
  } catch (error) {
    setUploadMessage(error.message || "Upload failed", true);
  } finally {
    uploadBtn.disabled = false;
  }
});

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  askBtn.disabled = true;

  const projectId = document.getElementById("project-id").value.trim();
  const question = questionTextarea.value.trim();

  if (!projectId) {
    alert("Project ID is required.");
    askBtn.disabled = false;
    return;
  }

  if (!question) {
    alert("Please enter a question.");
    askBtn.disabled = false;
    return;
  }

  // Remove empty state on first message
  if (messageCount === 0) {
    chatHistory.innerHTML = '';
  }

  const messageId = `msg-${messageCount}`;

  // Clear textarea immediately so question doesn't stay in input
  questionTextarea.value = '';

  // Add thinking message immediately
  const thinkingHtml = `
    <div class="message" id="${messageId}">
      <div class="message-question">Q: ${escapeHtml(question)}</div>
      <div class="message-answer">
        <h4>Answer</h4>
        <div class="message-answer-text thinking-indicator">
          <span class="thinking-dot">●</span>
          <span class="thinking-dot">●</span>
          <span class="thinking-dot">●</span>
        </div>
      </div>
    </div>
  `;

  chatHistory.insertAdjacentHTML('beforeend', thinkingHtml);
  messageCount++;

  // Auto-scroll to bottom
  setTimeout(() => {
    chatHistory.scrollTop = chatHistory.scrollHeight;
  }, 100);

  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        project_id: projectId,
        question,
        top_k: 4,
      }),
    });

    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.detail || "Chat failed");
    }

    // Replace thinking message with actual answer
    const messageEl = document.getElementById(messageId);
    if (messageEl) {
      messageEl.innerHTML = `
        <div class="message-question">Q: ${escapeHtml(question)}</div>
        <div class="message-answer">
          <h4>Answer</h4>
          <div class="message-answer-text">${escapeHtml(data.answer || 'No answer returned.')}</div>
        </div>
      `;
    }
  } catch (error) {
    // Replace thinking message with error
    const messageEl = document.getElementById(messageId);
    if (messageEl) {
      messageEl.innerHTML = `
        <div class="message-question">Q: ${escapeHtml(question)}</div>
        <div class="message-answer">
          <h4>Error</h4>
          <div class="message-answer-text" style="color: var(--err-text);">
            ${escapeHtml(error.message || 'Chat failed')}
          </div>
        </div>
      `;
    }
  } finally {
    askBtn.disabled = false;
    // Auto-scroll to bottom after response
    setTimeout(() => {
      chatHistory.scrollTop = chatHistory.scrollHeight;
    }, 100);
  }
});