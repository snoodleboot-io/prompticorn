"""What a profile listing shows, without loading any payload (PRO-131)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProfileSummary:
    """Listing metadata for one profile.

    Attributes:
        name: The profile's name.
        current_version: The highest stored version.
        updated_at: The ``created_at`` of that version, taken from the profile
            itself rather than the clock, so a listing is identical whether it
            came from the index or from a directory scan.
        description: The description of that version, read from the profile
            file and so rebuildable. Empty when there is none.
    """

    name: str
    current_version: int
    updated_at: str
    description: str = ""
