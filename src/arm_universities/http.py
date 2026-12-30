import logging
import time

import requests

from . import config

log = logging.getLogger(__name__)


class Client:
    """GET with an honest User-Agent, a pause between requests and retries of transient errors only."""

    def __init__(self, delay: float = config.HTTP_DELAY):
        self.session = requests.Session()
        self.session.headers["User-Agent"] = config.USER_AGENT
        self.delay = delay
        self._last = 0.0

    def get(self, url: str, etag: str | None = None, last_modified: str | None = None, **kwargs) -> requests.Response:
        """Validators of the previous download make the request conditional: an unchanged file answers HTTP 304."""
        headers = dict(kwargs.pop("headers", None) or {})
        if etag:
            headers["If-None-Match"] = etag
        if last_modified:
            headers["If-Modified-Since"] = last_modified
        last_error = None
        for attempt in range(1, config.HTTP_RETRIES + 1):
            wait = self.delay - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            try:
                response = self.session.get(url, headers=headers, timeout=config.HTTP_TIMEOUT, **kwargs)
                if response.status_code < 500 and response.status_code != 429:
                    response.raise_for_status()
                    return response
                last_error = requests.HTTPError(f"HTTP {response.status_code}", response=response)
            except requests.HTTPError:
                raise  # 4xx: repeating the request cannot help
            except requests.exceptions.SSLError as error:
                # Never answer this with verify=False: see "TLS" in EXAMPLES.md of arm-repo-template.
                raise RuntimeError(f"TLS verification failed for {url}: {error}") from error
            except requests.RequestException as error:
                last_error = error
            finally:
                self._last = time.monotonic()
            if attempt < config.HTTP_RETRIES:
                log.warning("GET %s: %s; retrying", url, last_error)
                time.sleep(3 * attempt)
        raise RuntimeError(f"GET {url} failed after {config.HTTP_RETRIES} attempts") from last_error
