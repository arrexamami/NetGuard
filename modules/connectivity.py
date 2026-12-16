import time
from ipaddress import ip_address
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def check_connectivity(url, timeout=2.5):
    try:
        parsed = urlsplit(url)
        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.hostname.lower() == "localhost"
        ):
            raise ValueError
        try:
            address = ip_address(parsed.hostname)
        except ValueError:
            address = None
        if address and (not address.is_global):
            raise ValueError
    except (AttributeError, TypeError, ValueError):
        return {
            "connected": False,
            "latency_ms": None,
            "status_code": None,
            "error": "Connectivity URL must be a public HTTP(S) endpoint.",
        }
    request = Request(url, headers={"User-Agent": "NetGuard/1.0"}, method="GET")
    started = time.perf_counter()
    try:
        with build_opener(_NoRedirect).open(request, timeout=timeout) as response:
            response.read(1)
            status_code = response.status
        return {
            "connected": 200 <= status_code < 500,
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
            "status_code": status_code,
            "error": None,
        }
    except HTTPError as exc:
        elapsed = round((time.perf_counter() - started) * 1000, 2)
        if 300 <= exc.code < 500:
            return {
                "connected": True,
                "latency_ms": elapsed,
                "status_code": exc.code,
                "error": None,
            }
        return {
            "connected": False,
            "latency_ms": None,
            "status_code": exc.code,
            "error": f"HTTP status {exc.code}",
        }
    except (URLError, TimeoutError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        return {
            "connected": False,
            "latency_ms": None,
            "status_code": None,
            "error": str(reason)[:200],
        }
