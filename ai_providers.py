"""Direct provider requests. Keys stay in memory unless Windows storage is requested."""
import ctypes
from ctypes import wintypes
import http.client
import json
import os
from pathlib import Path
import re
import tempfile

# Provider destinations never come from generated files, projects, or user model IDs.
ENDPOINTS = {
    "OpenAI": ("api.openai.com", "/v1/chat/completions"),
    "Anthropic": ("api.anthropic.com", "/v1/messages"),
    "Gemini": ("generativelanguage.googleapis.com", "/v1beta/openai/chat/completions"),
    "OpenRouter": ("openrouter.ai", "/api/v1/chat/completions"),
    "Ollama": ("127.0.0.1", "/v1/chat/completions"),
}
EXAMPLES = {"OpenAI": "gpt-4.1-mini", "Anthropic": "claude-sonnet-4-5", "Gemini": "gemini-2.5-flash",
            "OpenRouter": "openai/gpt-4.1-mini", "Ollama": "qwen2.5-coder:7b"}


class AIError(Exception):
    pass


def validate(provider, model, key):
    if provider not in ENDPOINTS or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:/-]{0,149}", model):
        raise AIError("Select a provider and enter a valid model ID.")
    if provider != "Ollama" and not re.fullmatch(r"[!-~]{8,1024}", key):
        raise AIError(f"Enter a key for {provider} under Connections.")


def complete(provider, model, key, prompt, limit):
    return _request(provider, model, key, prompt, limit)


def models(provider, key):
    return _request(provider, "list", key, None, 0)


def _request(provider, model, key, prompt, limit):
    validate(provider, model, key)
    host, path = ENDPOINTS[provider]
    headers = {"Content-Type": "application/json"}
    if provider == "Anthropic":
        headers.update({"x-api-key": key, "anthropic-version": "2023-06-01"})
    elif provider != "Ollama":
        headers["Authorization"] = "Bearer " + key
    payload = {"model": model, "messages": [{"role": "user", "content": prompt}],
               "max_completion_tokens" if provider == "OpenAI" else "max_tokens": limit}
    conn = (http.client.HTTPConnection(host, 11434, timeout=150) if provider == "Ollama"
            else http.client.HTTPSConnection(host, timeout=120))
    try:
        if prompt is None:
            path = path.removesuffix("/chat/completions").removesuffix("/messages") + "/models"
            conn.request("GET", path, headers=headers)
        else:
            conn.request("POST", path, body=json.dumps(payload).encode(), headers=headers)
        response = conn.getresponse()
        if response.status != 200:
            hint = {401: "Check the API key.", 403: "Check account permissions.",
                    429: "Check rate limits and billing.", 402: "Check available credit."}.get(
                        response.status, "Check the model ID, access and token limit.")
            raise AIError(f"{provider} returned HTTP {response.status}. {hint}")
        data = json.loads(response.read(8_000_000 if prompt is None else 2_000_000))
        if prompt is None:
            return sorted({m["id"] for m in data["data"]
                           if re.fullmatch(r"[A-Za-z0-9][a-zA-Z0-9_.:/-]{0,149}", m["id"])})
        usage = data.get("usage") or {}
        if provider == "Anthropic":
            result = "\n".join(x["text"] for x in data["content"] if x.get("type") == "text")
            truncated = data.get("stop_reason") == "max_tokens"
        else:
            choice = data["choices"][0]
            result = choice["message"]["content"]
            truncated = choice.get("finish_reason") == "length"
        if truncated and limit > 128:
            raise AIError(f"{provider} hit the output limit. Increase it or simplify the game.")
        if not isinstance(result, str) or not result.strip():
            raise AIError(f"{provider} returned no text. Try another model or increase the output limit.")
        return (result.strip(), int(usage.get("input_tokens", usage.get("prompt_tokens", 0))),
                int(usage.get("output_tokens", usage.get("completion_tokens", 0))))
    except (OSError, http.client.HTTPException):
        raise AIError(f"Cannot connect to {provider}. Check the network or local server.") from None
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        raise AIError(f"Unexpected reply from {provider}. Check model compatibility.") from None
    finally:
        conn.close()


class Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_ubyte))]


def protect(data, encrypt):
    # DPAPI, current Windows user, no UI. No plaintext fallback.
    buf = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
    src, dst = Blob(len(buf), buf), Blob()
    api = ctypes.windll.crypt32
    fn = api.CryptProtectData if encrypt else api.CryptUnprotectData
    if not fn(ctypes.byref(src), None, None, None, None, 1, ctypes.byref(dst)):
        raise AIError("Windows could not access this saved key. Re-enter it for this session.")
    try:
        return ctypes.string_at(dst.data, dst.size)
    finally:
        ctypes.windll.kernel32.LocalFree(dst.data)


def key_path(provider):
    if provider not in ENDPOINTS or provider == "Ollama":
        raise AIError("This provider does not use stored keys.")
    return Path(os.environ["LOCALAPPDATA"]) / "Game Creations Engine" / (provider + ".dpapi")


def save_key(provider, value):
    path = key_path(provider)
    if not value:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    encrypted = protect((provider + "\n" + value).encode(), True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        file.write(encrypted)
    os.replace(file.name, path)


def load_key(provider):
    path = key_path(provider)
    if not path.exists():
        return ""
    stored = protect(path.read_bytes(), False).decode()
    if not stored.startswith(provider + "\n"):
        raise AIError("Saved key belongs to a different provider.")
    return stored.split("\n", 1)[1]
