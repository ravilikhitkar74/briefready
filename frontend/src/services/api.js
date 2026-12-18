const API_BASE = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(
  /\/+$/,
  ''
);

export const ALLOWED_FILE_EXTENSIONS = ['.pdf', '.docx', '.txt', '.md'];
export const MAX_FILE_BYTES = 5 * 1024 * 1024; // 5 MB (matches backend)
const DEFAULT_REQUEST_TIMEOUT_MS = 90_000;
const HEALTH_TIMEOUT_MS = 15_000;

function createApiError(message, status = 0) {
  const error = new Error(message);
  error.status = status;
  return error;
}

async function parseErrorMessage(res, fallback) {
  const data = await res.json().catch(() => null);
  const detail = data?.detail;

  if (typeof detail === 'string' && detail.trim()) {
    return detail.trim();
  }
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0]?.msg;
    if (typeof first === 'string' && first.trim()) {
      return first.trim();
    }
  }

  if (res.status === 413) {
    return 'File exceeds the 5 MB upload limit. Please upload a smaller file.';
  }
  if (res.status === 415) {
    return 'Unsupported file type. Upload a .pdf, .docx, .txt, or .md file.';
  }
  return fallback;
}

async function requestWithTimeout(
  url,
  options = {},
  timeoutMs = DEFAULT_REQUEST_TIMEOUT_MS
) {
  const controller = new AbortController();
  let timedOut = false;
  const externalSignal = options.signal;

  const onExternalAbort = () => controller.abort();
  if (externalSignal) {
    if (externalSignal.aborted) {
      controller.abort();
    } else {
      externalSignal.addEventListener('abort', onExternalAbort, { once: true });
    }
  }

  const timerId = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeoutMs);

  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } catch (err) {
    if (timedOut) {
      throw createApiError(
        'The server took too long to respond. If it was waking up from sleep, please try again.',
        408
      );
    }
    if (err?.name === 'AbortError') {
      throw err;
    }
    throw createApiError(
      'Could not reach the BriefReady backend. Make sure the server is running and try again.',
      0
    );
  } finally {
    clearTimeout(timerId);
    if (externalSignal) {
      externalSignal.removeEventListener('abort', onExternalAbort);
    }
  }
}

export async function checkHealth({ timeoutMs = HEALTH_TIMEOUT_MS } = {}) {
  try {
    const res = await requestWithTimeout(`${API_BASE}/health`, {}, timeoutMs);
    if (!res.ok) throw new Error('Backend unhealthy');
    return await res.json();
  } catch {
    return { status: 'offline' };
  }
}

export async function analyzeRequest(text, options = {}) {
  const res = await requestWithTimeout(
    `${API_BASE}/analyze`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
      signal: options.signal,
    },
    options.timeoutMs
  );

  if (!res.ok) {
    const message = await parseErrorMessage(
      res,
      'Analysis failed. Make sure the backend is running.'
    );
    throw createApiError(message, res.status);
  }

  return await res.json();
}

export async function analyzeFile(file, options = {}) {
  if (!file) {
    throw createApiError('Please select a file to upload.', 400);
  }

  const name = file.name || '';
  const dotIndex = name.lastIndexOf('.');
  const ext = dotIndex >= 0 ? name.slice(dotIndex).toLowerCase() : '';

  if (!ALLOWED_FILE_EXTENSIONS.includes(ext)) {
    throw createApiError(
      `Unsupported file type '${ext || 'unknown'}'. Upload a .pdf, .docx, .txt, or .md file.`,
      415
    );
  }

  if (file.size === 0) {
    throw createApiError('The selected file is empty.', 400);
  }

  if (file.size > MAX_FILE_BYTES) {
    throw createApiError(
      'File exceeds the 5 MB upload limit. Please upload a smaller file.',
      413
    );
  }

  const formData = new FormData();
  formData.append('file', file);

  // Leave Content-Type unset so the browser attaches the multipart boundary
  const res = await requestWithTimeout(
    `${API_BASE}/analyze-file`,
    {
      method: 'POST',
      body: formData,
      signal: options.signal,
    },
    options.timeoutMs
  );

  if (!res.ok) {
    const message = await parseErrorMessage(
      res,
      'File analysis failed. Please check the file and try again.'
    );
    throw createApiError(message, res.status);
  }

  return await res.json();
}

export async function resolveRequest(originalText, replyText, options = {}) {
  const res = await requestWithTimeout(
    `${API_BASE}/resolve`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        original_text: originalText,
        reply_text: replyText,
      }),
      signal: options.signal,
    },
    options.timeoutMs
  );

  if (!res.ok) {
    const message = await parseErrorMessage(
      res,
      'Could not re-analyze with client reply.'
    );
    throw createApiError(message, res.status);
  }

  return await res.json();
}