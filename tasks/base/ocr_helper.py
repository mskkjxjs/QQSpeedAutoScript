"""ROI-scoped PaddleOCR (pponnxcr) helpers returning ALAS ClickButton objects."""
from dataclasses import dataclass
from typing import Iterable, List, Optional, Tuple

import numpy as np

from module.base.button import ClickButton
from module.base.utils import corner2area, crop
from module.logger import logger
from module.ocr.models import OCR_MODEL


@dataclass
class OcrMatch:
    text: str
    box: Tuple[int, int, int, int]
    score: float

    def to_button(self, name: Optional[str] = None) -> ClickButton:
        return ClickButton(area=self.box, name=name or f'OCR_{self.text}')


def ocr_detect_in_roi(
    image: np.ndarray,
    roi: Optional[Tuple[int, int, int, int]] = None,
    min_score: float = 0.60,
) -> List[OcrMatch]:
    """
    Run pponnxcr detect_and_ocr on `roi` (or full image) and map boxes back to
    full 1280x720 screenshot coordinates.
    """
    if image is None or image.size == 0:
        return []

    if roi is not None:
        ox, oy = int(roi[0]), int(roi[1])
        sub = crop(image, roi, copy=False)
    else:
        ox, oy = 0, 0
        sub = image

    if sub.size == 0:
        return []

    results = OCR_MODEL.zhs.detect_and_ocr(sub)
    matches: List[OcrMatch] = []
    for r in results:
        if r.score < min_score:
            continue
        x1, y1, x2, y2 = corner2area(r.box)
        box = (int(x1) + ox, int(y1) + oy, int(x2) + ox, int(y2) + oy)
        matches.append(OcrMatch(text=r.ocr_text.strip(), box=box, score=float(r.score)))
    return matches


def ocr_find_text(
    image: np.ndarray,
    targets: Iterable[str],
    roi: Optional[Tuple[int, int, int, int]] = None,
    exact: bool = False,
    exclude: Iterable[str] = (),
    min_score: float = 0.65,
    log: bool = False,
) -> Optional[OcrMatch]:
    """
    Find the first OCR box matching any keyword in `targets` (in priority order).
    """
    if isinstance(targets, str):
        target_list = [targets]
    else:
        target_list = [t.strip() for t in targets if t and t.strip()]
    if not target_list:
        return None

    exclude_list = [e for e in exclude if e]
    matches = ocr_detect_in_roi(image, roi=roi, min_score=min_score)

    for target in target_list:
        for m in matches:
            if any(ex in m.text for ex in exclude_list):
                continue
            matched = (m.text == target) if exact else (target in m.text)
            if matched:
                if log:
                    logger.info(f'OCR hit "{m.text}" (target="{target}", score={m.score:.2f}) @ {m.box}')
                return m
    return None
