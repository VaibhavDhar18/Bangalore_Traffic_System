"""
Lightweight IOU-based tracker to satisfy `from sort import Sort` dependency.
This is a simplified implementation (no Kalman filter). It assigns IDs based on
greedy IOU matching between current detections and existing tracks.

Input to update(dets): ndarray of shape (N, 5) -> [x1, y1, x2, y2, score]
Return: ndarray of shape (M, 5) -> [x1, y1, x2, y2, id]
"""
from __future__ import annotations

import itertools
from typing import Dict, List

import numpy as np


def iou(boxA, boxB):
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])
    if xB <= xA or yB <= yA:
        return 0.0
    inter = (xB - xA) * (yB - yA)
    areaA = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
    areaB = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])
    return inter / float(areaA + areaB - inter + 1e-6)


class Track:
    _ids = itertools.count(1)

    def __init__(self, bbox, score):
        self.id = next(self._ids)
        self.bbox = bbox  # [x1,y1,x2,y2]
        self.score = score
        self.age = 0  # frames since last update

    def update(self, bbox, score):
        self.bbox = bbox
        self.score = score
        self.age = 0


class Sort:
    def __init__(self, max_age: int = 5, iou_threshold: float = 0.3):
        self.max_age = max_age
        self.iou_threshold = iou_threshold
        self.tracks: Dict[int, Track] = {}

    def update(self, detections: np.ndarray) -> np.ndarray:
        """
        detections: Nx5 [x1,y1,x2,y2,score]
        returns: Mx5 [x1,y1,x2,y2,id]
        """
        if detections is None or len(detections) == 0:
            # age existing tracks
            self._age_tracks()
            return np.empty((0, 5))

        dets = np.asarray(detections)
        if dets.ndim != 2 or dets.shape[1] < 4:
            return np.empty((0, 5))

        # match detections to existing tracks by IOU (greedy)
        assigned_tracks = set()
        assigned_dets = set()
        matches: List[tuple[int, int]] = []

        track_items = list(self.tracks.items())
        for det_idx, det in enumerate(dets):
            best_iou = 0.0
            best_track = None
            for track_id, track in track_items:
                if track_id in assigned_tracks:
                    continue
                ov = iou(det[:4], track.bbox)
                if ov > best_iou:
                    best_iou = ov
                    best_track = track_id
            if best_track is not None and best_iou >= self.iou_threshold:
                matches.append((best_track, det_idx))
                assigned_tracks.add(best_track)
                assigned_dets.add(det_idx)

        # update matched tracks
        for track_id, det_idx in matches:
            det = dets[det_idx]
            self.tracks[track_id].update(det[:4], det[4] if det.shape[0] > 4 else 1.0)

        # create new tracks for unmatched dets
        for det_idx, det in enumerate(dets):
            if det_idx in assigned_dets:
                continue
            new_track = Track(det[:4], det[4] if det.shape[0] > 4 else 1.0)
            self.tracks[new_track.id] = new_track

        # age unmatched tracks and drop stale
        self._age_tracks()

        # output current active tracks
        outputs = []
        for track in self.tracks.values():
            outputs.append([*track.bbox, track.id])
        return np.array(outputs, dtype=float) if outputs else np.empty((0, 5))

    def _age_tracks(self):
        stale = []
        for track_id, track in self.tracks.items():
            track.age += 1
            if track.age > self.max_age:
                stale.append(track_id)
        for tid in stale:
            self.tracks.pop(tid, None)








