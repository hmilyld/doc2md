"""
PDF to Markdown converter — FastAPI backend using Microsoft MarkItDown.
"""

import asyncio
import logging
import os
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from markitdown import MarkItDown
from starlette.middleware.cors import CORSMiddleware

from app.converters import RobustPdfConverter

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create a singleton instance of RobustPdfConverter for PDF files
_robust_converter = RobustPdfConverter(timeout=300)

# Create a singleton instance of MarkItDown for other formats
_markitdown_converter = MarkItDown()

app = FastAPI(
    title="DOC2MD — Document to Markdown Converter",
    description="Free online tool to convert documents (PDF, Word, Excel, PPT, etc.) to clean Markdown format using Microsoft MarkItDown.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve frontend
app.mount(
    "/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static"
)

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".xlsx",
    ".xls",
    ".pptx",
    ".epub",
    ".txt",
    ".csv",
    ".html",
    ".htm",
    ".json",
    ".jsonl",
    ".md",
    ".markdown",
}


@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the frontend."""
    index_path = Path(__file__).parent / "static" / "index.html"
    return HTMLResponse(content=index_path.read_text(encoding="utf-8"))


@app.get("/api/health")
async def health():
    """Health check endpoint for Docker / load balancers."""
    return {"status": "ok"}


@app.post("/api/convert")
async def convert_file(file: UploadFile = File(...)):
    """
    Upload a document and receive its Markdown representation.

    - **file**: Document file — PDF, DOCX, XLSX, XLS, PPTX, EPUB, TXT, CSV, HTML, JSON, Markdown (max 50MB)
    - Returns: JSON with `filename`, `markdown`, `char_count`, and `stats` (for PDFs)
    """
    # Validate extension
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided.")

    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{suffix}'. Supported: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    # Read and check size
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large ({len(content) / 1024 / 1024:.1f}MB). Maximum is 50MB.",
        )

    # Convert with appropriate converter
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(content)
            tmp_path = tmp.name

        # Use robust converter for PDFs, MarkItDown for other formats
        if suffix == ".pdf":
            logger.info(f"Converting PDF file: {file.filename}")
            # Run the synchronous converter in a thread executor to avoid blocking the event loop
            loop = asyncio.get_event_loop()
            markdown_text, stats = await loop.run_in_executor(
                None, _robust_converter.convert, tmp_path
            )

            return JSONResponse(
                content={
                    "filename": file.filename,
                    "markdown": markdown_text,
                    "char_count": len(markdown_text),
                    "stats": {
                        "total_pages": stats.total_pages,
                        "converted_pages": stats.converted_pages,
                        "skipped_pages": stats.skipped_pages,
                        "failed_pages": stats.failed_pages,
                        "conversion_time": round(stats.conversion_time, 2),
                    },
                }
            )
        else:
            # Use MarkItDown for non-PDF formats
            logger.info(f"Converting {suffix} file: {file.filename}")
            # Run the synchronous converter in a thread executor to avoid blocking the event loop
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None, _markitdown_converter.convert, tmp_path
            )
            markdown_text = result.text_content or ""

            return JSONResponse(
                content={
                    "filename": file.filename,
                    "markdown": markdown_text,
                    "char_count": len(markdown_text),
                    "stats": {
                        "total_pages": 1,
                        "converted_pages": 1,
                        "skipped_pages": 0,
                        "failed_pages": [],
                        "conversion_time": 0,
                    },
                }
            )
    except Exception as e:
        logger.error(f"Conversion failed for {file.filename}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Conversion failed: {str(e)}",
        )
    finally:
        # Clean up temp file
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
