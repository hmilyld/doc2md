"""
Robust PDF converter with per-page error handling and fallback mechanisms.

This module addresses the issue where long PDFs fail to convert completely:
- MarkItDown's default PDF converter discards ALL results if ANY page fails
- This converter processes each page individually, skipping failed pages
- Uses PyMuPDF (fitz) as a fallback when pdfplumber fails
"""

import io
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class ConversionStats:
    """Statistics from PDF conversion."""
    total_pages: int = 0
    converted_pages: int = 0
    skipped_pages: int = 0
    failed_pages: list = field(default_factory=list)
    conversion_time: float = 0.0


class RobustPdfConverter:
    """
    PDF converter with per-page error handling and fallback mechanisms.

    This converter addresses the issue where MarkItDown's default PDF converter
    discards all results if any single page fails to process. Instead, it:
    1. Processes each page individually in a try/except block
    2. If a page fails, logs the error and continues with the next page
    3. Uses PyMuPDF (fitz) as a fallback for failed pages
    4. Provides detailed conversion statistics
    """

    def __init__(self, timeout: int = 300):
        """
        Initialize the robust PDF converter.

        Args:
            timeout: Maximum time in seconds for conversion (default: 300)
        """
        self.timeout = timeout
        self._pdfplumber = None
        self._pdfminer = None
        self._fitz = None
        self._import_dependencies()

    def _import_dependencies(self):
        """Import PDF processing dependencies with graceful fallback."""
        try:
            import pdfplumber
            self._pdfplumber = pdfplumber
        except ImportError:
            logger.warning("pdfplumber not available, will use fallback methods")

        try:
            import pdfminer.high_level
            self._pdfminer = pdfminer.high_level
        except ImportError:
            logger.warning("pdfminer not available, will use fallback methods")

        try:
            import fitz  # PyMuPDF
            self._fitz = fitz
        except ImportError:
            logger.warning("PyMuPDF not available, will use other fallback methods")

    def can_convert(self, file_path: str) -> bool:
        """Check if this converter can handle the given file."""
        suffix = Path(file_path).suffix.lower()
        return suffix == ".pdf"

    def convert(self, file_path: str) -> tuple[str, ConversionStats]:
        """
        Convert PDF to Markdown with per-page error handling.

        Args:
            file_path: Path to the PDF file

        Returns:
            Tuple of (markdown_content, conversion_stats)

        Raises:
            ValueError: If the file cannot be read
            RuntimeError: If no conversion method succeeds
        """
        start_time = time.time()
        stats = ConversionStats()

        # Read the PDF file
        try:
            pdf_bytes = Path(file_path).read_bytes()
        except Exception as e:
            raise ValueError(f"Cannot read PDF file: {e}")

        # Try conversion methods in order of preference
        markdown_parts = []

        # Method 1: Try pdfplumber with per-page error handling
        if self._pdfplumber:
            try:
                parts, partial_stats = self._convert_with_pdfplumber(pdf_bytes, start_time)
                markdown_parts.extend(parts)
                stats.total_pages = partial_stats.total_pages
                stats.converted_pages += partial_stats.converted_pages
                stats.skipped_pages += partial_stats.skipped_pages
                stats.failed_pages.extend(partial_stats.failed_pages)
            except Exception as e:
                logger.error(f"pdfplumber conversion failed: {e}")

        # Method 2: If pdfplumber failed or not available, try pdfminer
        if not markdown_parts and self._pdfminer:
            try:
                parts, partial_stats = self._convert_with_pdfminer(pdf_bytes)
                markdown_parts.extend(parts)
                # For pdfminer, use max() to preserve the larger total_pages
                stats.total_pages = max(stats.total_pages, partial_stats.total_pages)
                stats.converted_pages += partial_stats.converted_pages
                stats.skipped_pages += partial_stats.skipped_pages
                stats.failed_pages.extend(partial_stats.failed_pages)
            except Exception as e:
                logger.error(f"pdfminer conversion failed: {e}")

        # Method 3: If both failed, try PyMuPDF
        if not markdown_parts and self._fitz:
            try:
                parts, partial_stats = self._convert_with_pymupdf(pdf_bytes, start_time)
                markdown_parts.extend(parts)
                # For PyMuPDF, use max() to preserve the larger total_pages
                stats.total_pages = max(stats.total_pages, partial_stats.total_pages)
                stats.converted_pages += partial_stats.converted_pages
                stats.skipped_pages += partial_stats.skipped_pages
                stats.failed_pages.extend(partial_stats.failed_pages)
            except Exception as e:
                logger.error(f"PyMuPDF conversion failed: {e}")

        # Combine results
        markdown_content = "\n\n".join(markdown_parts)
        stats.conversion_time = time.time() - start_time

        # Raise error if no conversion method succeeded
        if not markdown_content:
            raise RuntimeError(
                "All PDF conversion methods failed. "
                "Please ensure the PDF is valid and not encrypted."
            )

        return markdown_content, stats

    def _convert_with_pdfplumber(
        self, pdf_bytes: bytes, start_time: float
    ) -> tuple[list[str], ConversionStats]:
        """
        Convert PDF using pdfplumber with per-page error handling.

        Args:
            pdf_bytes: PDF file content as bytes
            start_time: Start time of the conversion

        Returns:
            Tuple of (list of markdown parts, conversion statistics)
        """
        stats = ConversionStats()
        markdown_parts = []

        pdf_bytes_io = io.BytesIO(pdf_bytes)

        try:
            with self._pdfplumber.open(pdf_bytes_io) as pdf:
                stats.total_pages = len(pdf.pages)

                for page_idx, page in enumerate(pdf.pages):
                    # Check timeout before processing each page
                    if time.time() - start_time > self.timeout:
                        logger.warning(
                            f"Timeout reached after processing {page_idx} pages"
                        )
                        break

                    try:
                        # Plain text page: basic extraction
                        text = page.extract_text()
                        if text and text.strip():
                            markdown_parts.append(text.strip())
                            stats.converted_pages += 1
                        else:
                            # Count blank pages as converted but without content
                            stats.converted_pages += 1

                    except Exception as e:
                        # Log the error but continue with next page
                        logger.warning(
                            f"Failed to process page {page_idx + 1}: {e}"
                        )
                        stats.failed_pages.append(page_idx + 1)
                        stats.skipped_pages += 1

                        # Try PyMuPDF as fallback for this specific page
                        if self._fitz:
                            try:
                                fallback_text = self._extract_page_with_pymupdf(
                                    pdf_bytes, page_idx
                                )
                                if fallback_text and fallback_text.strip():
                                    markdown_parts.append(fallback_text)
                                    # Page was recovered, remove from failed
                                    if page_idx + 1 in stats.failed_pages:
                                        stats.failed_pages.remove(page_idx + 1)
                                    stats.converted_pages += 1
                                    stats.skipped_pages -= 1  # Adjust since we recovered
                            except Exception as fallback_e:
                                logger.warning(
                                    f"PyMuPDF fallback also failed for page {page_idx + 1}: {fallback_e}"
                                )
                    finally:
                        # Always close the page to free memory
                        try:
                            page.close()
                        except Exception:
                            pass  # Ignore close errors

        except Exception as e:
            logger.error(f"pdfplumber failed to open PDF: {e}")
            raise

        return markdown_parts, stats

    def _convert_with_pdfminer(
        self, pdf_bytes: bytes
    ) -> tuple[list[str], ConversionStats]:
        """
        Convert PDF using pdfminer.

        Args:
            pdf_bytes: PDF file content as bytes

        Returns:
            Tuple of (list of markdown parts, conversion statistics)
        """
        stats = ConversionStats()
        pdf_bytes_io = io.BytesIO(pdf_bytes)

        try:
            text = self._pdfminer.extract_text(pdf_bytes_io)
            if text and text.strip():
                # pdfminer doesn't provide page count easily, estimate from text length
                # A typical page has ~2000-3000 characters
                estimated_pages = max(1, len(text) // 2500)
                stats.total_pages = estimated_pages
                stats.converted_pages = estimated_pages
                return [text.strip()], stats
        except Exception as e:
            logger.error(f"pdfminer extraction failed: {e}")
            raise

        return [], stats

    def _convert_with_pymupdf(
        self, pdf_bytes: bytes, start_time: float
    ) -> tuple[list[str], ConversionStats]:
        """
        Convert PDF using PyMuPDF (fitz).

        Args:
            pdf_bytes: PDF file content as bytes
            start_time: Start time of the conversion

        Returns:
            Tuple of (list of markdown parts, conversion statistics)
        """
        stats = ConversionStats()
        markdown_parts = []

        try:
            doc = self._fitz.open(stream=pdf_bytes, filetype="pdf")
            stats.total_pages = len(doc)

            for page_idx in range(len(doc)):
                # Check timeout before processing each page
                if time.time() - start_time > self.timeout:
                    logger.warning(
                        f"Timeout reached after processing {page_idx} pages"
                    )
                    break

                try:
                    page = doc[page_idx]
                    text = page.get_text()
                    if text and text.strip():
                        markdown_parts.append(text.strip())
                        stats.converted_pages += 1
                    else:
                        # Count blank pages as converted but without content
                        stats.converted_pages += 1
                except Exception as e:
                    logger.warning(
                        f"PyMuPDF failed to process page {page_idx + 1}: {e}"
                    )
                    stats.failed_pages.append(page_idx + 1)
                    stats.skipped_pages += 1

            doc.close()

        except Exception as e:
            logger.error(f"PyMuPDF failed to open PDF: {e}")
            raise

        return markdown_parts, stats

    def _extract_page_with_pymupdf(self, pdf_bytes: bytes, page_idx: int) -> Optional[str]:
        """
        Extract a single page using PyMuPDF as fallback.

        Args:
            pdf_bytes: PDF file content as bytes
            page_idx: Index of the page to extract

        Returns:
            Extracted text or None if failed
        """
        doc = None
        try:
            doc = self._fitz.open(stream=pdf_bytes, filetype="pdf")
            if page_idx < len(doc):
                page = doc[page_idx]
                text = page.get_text()
                return text.strip() if text else None
        except Exception as e:
            logger.warning(f"PyMuPDF fallback failed for page {page_idx + 1}: {e}")
        finally:
            # Always close the document to prevent resource leaks
            if doc:
                try:
                    doc.close()
                except Exception:
                    pass

        return None
