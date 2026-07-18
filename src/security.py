import hashlib
import hmac
from fastapi import HTTPException, Request, status
from src.config_loader import settings


async def verify_github_signature(request: Request) -> bytes:
    """Computes HMAC-SHA256 signature of the raw body to verify origin."""
    signature_header = request.headers.get("X-Hub-Signature-256")
    if not signature_header:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="X-Hub-Signature-256 header missing.",
        )

    try:
        sha_name, signature = signature_header.split("=")
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid signature format.",
        )

    if sha_name != "sha256":
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Algorithm not supported.",
        )

    raw_body = await request.body()
    mac = hmac.new(
        settings.github_webhook_secret.encode("utf-8"),
        msg=raw_body,
        digestmod=hashlib.sha256,
    )

    if not hmac.compare_digest(mac.hexdigest(), signature):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Signature validation failed. Untrusted request.",
        )

    return raw_body