from fastapi import Request
from urllib.parse import urlparse
from omgui.util.logger import get_logger

logger = get_logger()


def handle_slash_redirects(request: Request, headers: dict, base_path: str) -> dict:
    """
    Handle slash redirects from proxy target.

    FastAPI will handle trailing slashes by default. When running OMGUI
    behind a proxy, this will lead to issues because the redirect does not
    include the proxy base path. This function rewrites the Location header
    to include the proxy base path.

    ---

    To learn more about FastAPI's redirect_slashes behavior, see:
    https://fastapi.tiangolo.com/reference/fastapi
    """
    headers = dict(headers)
    request_host = f"{request.url.hostname}:{request.url.port}"

    if not (base_path.startswith("/") and base_path.endswith("/")):
        base_path_og = base_path
        base_path = f"/{base_path.strip('/')}/"
        logger.warning(
            "Reformulating improperly formed base_path '%s' to '%s'",
            base_path_og,
            base_path,
        )

    if "location" in headers:
        location = headers["location"]
        parsed = urlparse(location)
        redirect_host = parsed.netloc

        # Check if the redirect is internal
        if redirect_host == request_host:
            # Extract the path and rewrite it with the proxy base path
            # Note: hash is handled by browser, not HTTP response
            path = parsed.path.lstrip("/")
            query = f"?{request.url.query}" if request.url.query else ""
            new_location = f"{base_path}{path}{query}"
            headers["location"] = new_location
            logger.info("Rewriting proxy redirect from '%s%s' to '%s'", parsed.path, query, new_location)

    return headers
