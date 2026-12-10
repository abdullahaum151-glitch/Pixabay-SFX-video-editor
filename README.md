# Pixabay SFX Video Editor

A private MCP-powered helper for finding sound effects in Pixabay's official library and adding user-selected SFX to videos with FFmpeg.

## Important integration limits

- Pixabay's documented public API does not currently expose a dedicated sound-effects search/download endpoint. This project therefore opens official Pixabay SFX search pages and does not scrape pages, automate sign-in, or bypass download controls.
- A remote MCP server cannot automatically read an arbitrary video attached inside a Claude chat. The video must be uploaded separately to the editor service through an authenticated upload flow (planned next).
- The first MVP will let you provide a video and a sound-effect file that you are authorized to use, preview the proposed placement, and render an MP4 while preserving the original audio by default.

## Requirements

- Python 3.11+
- FFmpeg and ffprobe installed and available on PATH

## Local setup

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -e .
python -m pixabay_sfx_editor
```

The MCP server uses Streamable HTTP at `/mcp`. Do not expose it publicly until authentication and HTTPS are configured.

## Security and licensing

- Never commit passwords, API keys, OAuth tokens, videos, or audio files.
- Do not send your Google, Pixabay, or GitHub password in chat.
- Download sound effects using Pixabay's own interface and follow the license and restrictions shown for each asset.
- Keep uploaded media in a private workspace and delete it when no longer needed.
