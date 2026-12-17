"""Save a small, padded image of a license plate (used for the plates table)."""
import os

import cv2


def save_plate_crop(frame, bbox, path, height=90):
    """Crop bbox (x1, y1, x2, y2) from frame with a little padding, scale to `height` px, save as JPEG."""
    x1, y1, x2, y2 = bbox
    pad_x, pad_y = (x2 - x1) * 0.08, (y2 - y1) * 0.15
    h, w = frame.shape[:2]
    crop = frame[max(0, int(y1 - pad_y)):min(h, int(y2 + pad_y)),
                 max(0, int(x1 - pad_x)):min(w, int(x2 + pad_x))]
    if crop.size == 0:
        return False
    scale = height / crop.shape[0]
    crop = cv2.resize(crop, (max(1, int(crop.shape[1] * scale)), height), interpolation=cv2.INTER_AREA)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return bool(cv2.imwrite(path, crop))
