"""Pure single-condition rules. No communication or reference labels."""
from shared.models import Kind
from .models import GATEWAY, LOCAL, Observation, require_bool


def _gateway(kind: Kind, field: str, value: bool, requirement: str) -> Observation:
    require_bool(field, value)
    reason = requirement + (" is satisfied." if value else " is not satisfied.")
    return Observation(kind, field, value, "ACCEPT" if value else "REJECT", reason,
                       GATEWAY, "Fictional input only. No delivery was controlled.")


def authorization(authorized: bool) -> Observation:
    """Observe the synthetic permission flag."""
    return _gateway("AUTHORIZATION", "authorized", authorized, "The fictional permission requirement")


def length(size_within_policy: bool) -> Observation:
    """Observe a declared size condition without measuring traffic."""
    return _gateway("LENGTH", "size_within_policy", size_within_policy, "The declared size condition")


def freshness(fresh: bool) -> Observation:
    """Observe the supplied abstract freshness label."""
    return _gateway("FRESHNESS", "fresh", fresh, "The fictional freshness requirement")


def debug_lock(debug_locked: bool) -> Observation:
    """Report local model state, separately from acceptance outcomes."""
    require_bool("debug_locked", debug_locked)
    return Observation("DEBUG_LOCK", "debug_locked", debug_locked,
                       "LOCKED" if debug_locked else "UNLOCKED",
                       "The local lock flag is set." if debug_locked else "The local lock flag is clear.",
                       LOCAL, "Simulated state only. No physical or cryptographic verification.")


def integrity(image_approved: bool) -> Observation:
    """Read fictional approval metadata alone."""
    require_bool("image_approved", image_approved)
    return Observation("INTEGRITY", "image_approved", image_approved,
                       "ACCEPT" if image_approved else "REJECT",
                       "The model marks the image approved." if image_approved
                       else "The model marks the image unapproved.",
                       LOCAL, "Simulated approval only. No physical or cryptographic verification.")


def input_range(value_in_range: bool) -> Observation:
    """Read the abstract bounds classification."""
    return _gateway("INPUT_RANGE", "value_in_range", value_in_range, "The fictional bounds condition")
