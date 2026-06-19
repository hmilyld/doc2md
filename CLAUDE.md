# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

DOC2MD — a free online document-to-Markdown converter. Upload documents (PDF, Word, Excel, PPT, etc.) via the web UI or REST API, receive clean Markdown output powered by Microsoft MarkItDown. Hosted at doc2md.hmilyld.com.

## Commands

```bash
# Local dev
pip install -r requirements.txt
python -m app.main
# or
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Docker
docker build -t hmilyld/doc2md .
docker run -d -p 8000:8000 hmilyld/doc2md

# Publish to Docker Hub
./publish.sh              # builds + pushes :latest
./publish.sh v1.0.0       # builds + pushes :latest and :v1.0.0
```

## Architecture

Multi-module Python app, no database, no state.

- **`app/main.py`** — FastAPI backend. Two routes: `POST /api/convert` (accepts file upload, returns JSON `{filename, markdown, char_count, stats}`) and `GET /api/health`. Serves the SPA from `app/static/`. Uses async executors for PDF conversion to avoid blocking the event loop.
- **`app/converters/`** — Package containing document conversion logic.
  - **`app/converters/robust_pdf_converter.py`** — PDF converter with per-page error handling and fallback mechanisms. Uses pdfplumber as primary engine, PyMuPDF as fallback for failed pages.
- **`app/static/index.html`** — Self-contained SPA (vanilla HTML/CSS/JS, Vercel Geist design system). Handles drag-and-drop upload, calls the API, renders Markdown preview inline. Includes i18n system for 5 languages (zh, en, ja, ko, ru).
- **`Dockerfile`** — Multi-stage build (builder installs deps, runtime runs as non-root). Health check hits `/api/health`.
- **`docker-compose.yml`** — Single service, port 8000, 1GB memory limit.

Conversion flow: user uploads document -> FastAPI validates extension and size (50MB max) -> writes to temp file (suffix matches original extension) -> For PDFs: `RobustPdfConverter.convert()` with per-page error handling; For other formats: `MarkItDown().convert()` -> returns Markdown with conversion statistics -> temp file deleted.

## i18n System

Translations are inline in the `<script>` block as an `I18N` object with keys for 5 languages. Elements use `data-i18n="key"` attributes. Language detection: URL param `?lang=` > localStorage > `navigator.language` > fallback `zh`. The `t(key)` helper is used for dynamic JS strings. The `applyLanguage()` function updates all DOM elements, meta tags, and structured data.

## Key Constraints

- Supported extensions: `.pdf`, `.docx`, `.xlsx`, `.xls`, `.pptx`, `.epub`, `.txt`, `.csv`, `.html`, `.htm`, `.json`, `.jsonl`, `.md`, `.markdown`. Max size 50MB.
- All files processed in memory (temp file created then deleted in `finally` block). No persistent storage.
- Frontend is a single HTML file with inline CSS/JS — no build step, no framework.
- CORS is fully open (`allow_origins=["*"]`) for cross-origin API access.
- `tmp_path` is initialized to `None` before the `try` block to prevent `UnboundLocalError` in the `finally` clause.
- PDF conversion uses `RobustPdfConverter` with per-page error handling; other formats use `MarkItDown`.
- API returns `{filename, markdown, char_count, stats}` for all file types (stats includes `total_pages`, `converted_pages`, `skipped_pages`, `failed_pages`, `conversion_time`).
- PDF conversion runs in a thread executor to avoid blocking the async event loop.
