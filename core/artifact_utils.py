from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from django.conf import settings
from PIL import Image, ImageDraw, ImageFont

from core.custom_logger import CustomLogger


class ArtifactWriter:
    def __init__(self, subdir: str) -> None:
        self.base_dir = Path(settings.ARTIFACTS_DIR) / subdir
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.logger = CustomLogger("ArtifactWriter")

    def write_json(self, file_name: str, payload: Any) -> Path:
        output_path = self.base_dir / file_name
        with output_path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
        self.logger.info("artifact_json_written", {"path": str(output_path)})
        return output_path

    def write_text_screenshot(self, file_name: str, title: str, lines: list[str]) -> Path:
        width, height = 1600, max(900, 200 + (len(lines) * 28))
        image = Image.new("RGB", (width, height), color=(245, 248, 250))
        draw = ImageDraw.Draw(image)
        font = ImageFont.load_default()

        draw.text((30, 30), title, fill=(0, 0, 0), font=font)
        y = 80
        for line in lines:
            draw.text((30, y), line, fill=(20, 20, 20), font=font)
            y += 24

        output_path = self.base_dir / file_name
        image.save(output_path)
        self.logger.info("artifact_screenshot_written", {"path": str(output_path)})
        return output_path
