import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse

import httpx

CLOSED_PHRASES = (
    "no longer accepting",
    "position has been filled",
    "job is closed",
    "this job has expired",
    "posting has been removed",
    "no longer available",
    "this position is no longer",
    "job has been filled",
    "este puesto ya no está disponible",
    "offre expirée",
    "stelle nicht mehr verfügbar",
)

CAPTCHA_MARKERS = ("captcha", "cf-turnstile", "hcaptcha", "recaptcha", "verify you are human")

MAX_REDIRECTS = 5
MAX_BODY_BYTES = 1024 * 1024  # 1 MB
GENERIC_CAREERS_PATHS = ("/", "/careers", "/careers/", "/jobs", "/jobs/", "/search", "/search/")


@dataclass
class LivenessCheckResult:
    alive: bool | None  # True=open, False=closed, None=inconclusive (403/429/5xx/timeout)
    reason: str
    status_code: int | None = None


def is_safe_public_url(url: str) -> bool:
    """Validate URL is http/https and does not resolve to private/loopback/link-local/metadata."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False

    hostname = parsed.hostname
    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror:
        return False

    for info in infos:
        ip_str = info[4][0]
        try:
            ip = ipaddress.ip_address(ip_str)
        except ValueError:
            return False
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
            or ip.is_unspecified
        ):
            return False
    return True


async def check_url_liveness(url: str) -> LivenessCheckResult:
    """Perform SSRF-safe HTTP liveness check on a job URL."""
    current_url = url
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
            for _ in range(MAX_REDIRECTS + 1):
                if not is_safe_public_url(current_url):
                    return LivenessCheckResult(alive=None, reason="unsafe_url")

                resp = await client.get(
                    current_url,
                    headers={"User-Agent": "RemoteJobAggregator/1.0"},
                )

                if resp.status_code in (301, 302, 303, 307, 308):
                    location = resp.headers.get("location")
                    if not location:
                        return LivenessCheckResult(
                            alive=None, reason="invalid_redirect", status_code=resp.status_code
                        )
                    next_url = urljoin(current_url, location)
                    next_parsed = urlparse(next_url)
                    orig_parsed = urlparse(url)
                    if (
                        next_parsed.path in GENERIC_CAREERS_PATHS
                        and orig_parsed.path not in GENERIC_CAREERS_PATHS
                    ):
                        return LivenessCheckResult(
                            alive=False,
                            reason="redirect_generic_page",
                            status_code=resp.status_code,
                        )
                    current_url = next_url
                    continue

                if resp.status_code in (404, 410):
                    return LivenessCheckResult(
                        alive=False,
                        reason=f"http_{resp.status_code}",
                        status_code=resp.status_code,
                    )

                if resp.status_code in (403, 429) or resp.status_code >= 500:
                    return LivenessCheckResult(
                        alive=None,
                        reason=f"http_{resp.status_code}",
                        status_code=resp.status_code,
                    )

                body = resp.content[:MAX_BODY_BYTES].decode("utf-8", errors="ignore").lower()
                if any(marker in body for marker in CAPTCHA_MARKERS):
                    return LivenessCheckResult(
                        alive=None, reason="captcha_blocked", status_code=resp.status_code
                    )

                if any(phrase in body for phrase in CLOSED_PHRASES):
                    return LivenessCheckResult(
                        alive=False, reason="closed_phrase", status_code=resp.status_code
                    )

                return LivenessCheckResult(
                    alive=True, reason="http_ok", status_code=resp.status_code
                )

            return LivenessCheckResult(alive=None, reason="too_many_redirects")
    except (httpx.TimeoutException, httpx.TransportError):
        return LivenessCheckResult(alive=None, reason="timeout_or_network_error")
