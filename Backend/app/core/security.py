import hashlib
import hmac
import secrets

def generate_id(prefix: str = "proj") -> str:
    return f"{prefix}-{secrets.token_hex(6)}"

def hash_text(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()

def verify_secret(provided: str, expected: str) -> bool:
    return hmac.compare_digest(provided, expected)