"""Geometric cross (X) close-button detector.

Ported and hardened from MAAQQSpeed's CrossMatchHelper / CrossReco.
Detects flat X close buttons in QQ Speed Mobile by finding two intersecting,
near-perpendicular diagonal Hough line segments of similar length. Handles both
bright-on-dark glowing X icons and dark-on-light icons without depending on a
fixed bitmap.
"""
import math
from typing import Optional, Tuple

import cv2
import numpy as np

from module.base.button import ClickButton


def _line_len(line) -> float:
    x1, y1, x2, y2 = line
    return math.hypot(x2 - x1, y2 - y1)


def _line_angle(l1, l2) -> float:
    dx1, dy1 = l1[2] - l1[0], l1[3] - l1[1]
    dx2, dy2 = l2[2] - l2[0], l2[3] - l2[1]
    dot = dx1 * dx2 + dy1 * dy2
    m1 = math.hypot(dx1, dy1)
    m2 = math.hypot(dx2, dy2)
    if m1 < 1e-6 or m2 < 1e-6:
        return 180.0
    unit = max(-1.0, min(1.0, dot / (m1 * m2)))
    return math.degrees(math.acos(unit))


def _segment_orientation(line) -> float:
    x1, y1, x2, y2 = line
    return math.degrees(math.atan2(y2 - y1, x2 - x1)) % 180.0


def _is_diagonal(line) -> bool:
    ang = _segment_orientation(line)
    return (30.0 <= ang <= 60.0) or (120.0 <= ang <= 150.0)


def _on_segment(p, a, b, tol: float = 5.0) -> bool:
    return (
        min(a[0], b[0]) - tol <= p[0] <= max(a[0], b[0]) + tol
        and min(a[1], b[1]) - tol <= p[1] <= max(a[1], b[1]) + tol
    )


def _projection_ratio(p, a, b) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    den = dx * dx + dy * dy
    if den < 1e-9:
        return 0.5
    return ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / den


def _segments_intersect(l1, l2, tol: float = 5.0):
    x1, y1, x2, y2 = l1
    x3, y3, x4, y4 = l2
    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(denom) < 1e-9:
        return None
    px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / denom
    py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / denom
    if _on_segment((px, py), (x1, y1), (x2, y2), tol) and _on_segment((px, py), (x3, y3), (x4, y4), tol):
        return (px, py)
    return None


def _find_best_cross(lines):
    candidates = [line[0].tolist() for line in lines.reshape(-1, 1, 4)]
    n = len(candidates)
    best = None
    best_score = 0.0
    for i in range(n):
        l1 = candidates[i]
        if not _is_diagonal(l1):
            continue
        len1 = _line_len(l1)
        if len1 < 14.0 or len1 > 80.0:
            continue
        for j in range(i + 1, n):
            l2 = candidates[j]
            if not _is_diagonal(l2):
                continue
            len2 = _line_len(l2)
            if len2 < 14.0 or len2 > 80.0:
                continue
            if abs(len1 - len2) > min(len1, len2) * 0.4:
                continue
            angle = _line_angle(l1, l2)
            if abs(angle - 90.0) > 25.0:
                continue
            point = _segments_intersect(l1, l2)
            if point is None:
                continue
            t1 = _projection_ratio(point, (l1[0], l1[1]), (l1[2], l1[3]))
            t2 = _projection_ratio(point, (l2[0], l2[1]), (l2[2], l2[3]))
            if not (0.2 <= t1 <= 0.8 and 0.2 <= t2 <= 0.8):
                continue
            score = (1.0 - abs(angle - 90.0) / 90.0) * (min(len1, len2) / max(len1, len2))
            if score > best_score:
                best_score = score
                best = (l1, l2)
    return best, best_score


def find_cross_in_roi(
    image: np.ndarray,
    roi: Tuple[int, int, int, int] = (1160, 15, 1270, 125),
    name: str = 'GEOMETRIC_CROSS_X',
) -> Optional[ClickButton]:
    """
    Detect a geometric bright-white X close button inside `roi` = (x1, y1, x2, y2).
    Restricted to bright, low-saturation strokes so colorful lobby icons are never misidentified.
    """
    if image is None or image.size == 0:
        return None
    img_h, img_w = image.shape[:2]
    x1 = max(0, min(int(roi[0]), img_w))
    y1 = max(0, min(int(roi[1]), img_h))
    x2 = max(x1 + 1, min(int(roi[2]), img_w))
    y2 = max(y1 + 1, min(int(roi[3]), img_h))
    crop = image[y1:y2, x1:x2]
    if crop.size == 0:
        return None

    hsv = cv2.cvtColor(crop, cv2.COLOR_RGB2HSV)
    # Only keep bright, low-saturation pixels (white / light silver-blue X strokes)
    white_mask = cv2.inRange(hsv, (0, 0, 195), (180, 75, 255))
    edges = cv2.Canny(white_mask, 50, 150)
    lines = cv2.HoughLinesP(
        edges, 1, math.pi / 180.0, threshold=22, minLineLength=16, maxLineGap=5
    )
    if lines is None or lines.shape[0] < 2:
        return None

    best_cross, _ = _find_best_cross(lines)
    if best_cross is None:
        return None

    l1, l2 = best_cross
    bx1 = x1 + int(min(l1[0], l1[2], l2[0], l2[2]))
    by1 = y1 + int(min(l1[1], l1[3], l2[1], l2[3]))
    bx2 = x1 + int(max(l1[0], l1[2], l2[0], l2[2]))
    by2 = y1 + int(max(l1[1], l1[3], l2[1], l2[3]))
    bw, bh = bx2 - bx1, by2 - by1
    if bw < 16 or bh < 16 or bw > 70 or bh > 70:
        return None
    if max(bw, bh) / max(1, min(bw, bh)) > 1.5:
        return None

    return ClickButton(area=(bx1, by1, bx2, by2), name=name)
