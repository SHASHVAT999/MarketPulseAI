import os
from pathlib import Path

import httpx
import structlog

logger = structlog.get_logger(__name__)


class AttachmentService:
    """Handles secure downloading of exchange attachments (PDFs)."""

    def __init__(self, download_dir: str = ".data/attachments"):
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self.timeout = 30

    async def download_attachment(
        self, file_url: str, file_name: str
    ) -> tuple[str, int]:
        """Download an attachment from a URL to local storage.

        Args:
            file_url: Remote URL of the attachment.
            file_name: Target local file name.

        Returns:
            Tuple of (local_file_path, file_size_bytes).

        Raises:
            Exception if download fails.
        """
        # Ensure secure filename to prevent path traversal
        safe_name = "".join(c for c in file_name if c.isalnum() or c in "._-").strip()
        if not safe_name:
            safe_name = "attachment.pdf"

        file_path = self.download_dir / safe_name

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                async with client.stream("GET", file_url) as response:
                    response.raise_for_status()

                    with open(file_path, "wb") as f:
                        async for chunk in response.aiter_bytes(chunk_size=8192):
                            f.write(chunk)

            file_size = os.path.getsize(file_path)
            return str(file_path), file_size

        except Exception as e:
            logger.error("attachment_download_failed", url=file_url, error=str(e))
            if file_path.exists():
                os.remove(file_path)
            raise
