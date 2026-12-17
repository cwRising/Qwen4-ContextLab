"""Reconstruct a prompt for an individual audit without loading a model."""

import hashlib

from .corpus import build


def reconstruct(rows, trial_id):
    for row in rows:
        if row["id"] != trial_id:
            continue
        count = row.get("records")
        if type(count) is not int or not 5 <= count <= 262144:
            raise ValueError("No valid record count for this trial")
        data = build(row["seed"], count).prompt.encode()
        if hashlib.sha256(data).hexdigest() != row.get("prompt_sha256"):
            raise ValueError("Reconstructed prompt hash mismatch")
        return data
    raise ValueError("Unknown trial ID")
