"""Reachability of the URLs the datasets cite or download from.

Needs internet access and is deselected by default. Run with
``pytest tests/network -m network -n 8``.

The URLs are collected from each dataset's metadata (``url`` and ``doi``) and
from URL constants in the dataset classes and modules (download sources). URLs
built at runtime (f-strings) are not covered.

Only clear signs of a dead link fail: HTTP 404/410 and domains that no longer
resolve. Everything else (bot protection, server errors, timeouts, TLS issues)
is inconclusive and skipped with its reason.
"""

from __future__ import annotations

import importlib
import inspect
import warnings
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import pytest
import requests
from requests.adapters import HTTPAdapter
from urllib3.exceptions import InsecureRequestWarning, NameResolutionError
from urllib3.util.retry import Retry
from zen_creator import Dataset

import zen_europe.datasets.datasets as datasets_package

pytestmark = pytest.mark.network

TIMEOUT = 10
# some publishers reject the default python-requests user agent outright
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    )
}
DEAD = {404, 410}


def _dataset_modules() -> list[ModuleType]:
    """Import every module below zen_europe.datasets.datasets."""
    root = Path(datasets_package.__file__).parent
    return [
        importlib.import_module(
            ".".join(
                (datasets_package.__name__, *f.relative_to(root).with_suffix("").parts)
            )
        )
        for f in sorted(root.rglob("[!_]*.py"))
    ]


def _dataset_classes() -> list[type[Dataset]]:
    """All concrete Dataset subclasses defined in zen_europe."""
    found, stack = set(), [Dataset]
    while stack:
        for sub in stack.pop().__subclasses__():
            stack.append(sub)
            if sub.__module__.startswith("zen_europe") and not inspect.isabstract(sub):
                found.add(sub)
    return sorted(found, key=lambda c: c.__name__)


def _urls_in(value: object) -> Iterator[str]:
    """Complete URLs in a constant, searching tuples, lists and dicts."""
    if isinstance(value, str):
        if value.startswith(("http://", "https://")) and "{" not in value:
            yield value
    elif isinstance(value, (tuple, list)):
        for item in value:
            yield from _urls_in(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _urls_in(item)


def _collect_urls() -> dict[str, str]:
    """Map each URL to the first place it is defined in."""
    urls: dict[str, str] = {}
    for module in _dataset_modules():
        for url in _urls_in(list(vars(module).values())):
            urls.setdefault(url, module.__name__.rsplit(".", 1)[-1])
    for cls in _dataset_classes():
        # metadata is built without loading the data
        metadata = cls._set_metadata(object.__new__(cls))
        doi = metadata.doi
        if doi and not doi.startswith("http"):
            doi = f"https://doi.org/{doi}"
        candidates = [metadata.url, doi, *_urls_in(list(vars(cls).values()))]
        for url in filter(None, candidates):
            urls.setdefault(url, cls.__name__)
    # base URLs that downloads append file names to are not resources themselves
    return {
        url: source
        for url, source in urls.items()
        if not (url.endswith("/") and any(o != url and o.startswith(url) for o in urls))
    }


URLS = _collect_urls()


@pytest.fixture(scope="module")
def session() -> Iterator[requests.Session]:
    """Session that retries transient failures with backoff."""
    retry = Retry(
        total=1,
        backoff_factor=1,
        status_forcelist=[500, 502, 503, 504],
        allowed_methods=["HEAD", "GET"],
        raise_on_status=False,
    )
    with requests.Session() as s:
        s.headers.update(HEADERS)
        s.mount("https://", HTTPAdapter(max_retries=retry))
        s.mount("http://", HTTPAdapter(max_retries=retry))
        yield s


def _status(session: requests.Session, url: str, verify: bool = True) -> int:
    """HTTP status of the URL, falling back to GET for servers that reject HEAD."""
    status = session.head(
        url, allow_redirects=True, timeout=TIMEOUT, verify=verify
    ).status_code
    if status >= 400:
        # stream so large downloads are not fetched
        with session.get(
            url, allow_redirects=True, timeout=TIMEOUT, verify=verify, stream=True
        ) as r:
            status = r.status_code
    return status


def _cause(error: requests.RequestException) -> BaseException:
    """The underlying urllib3 error behind a requests error."""
    return getattr(error.args[0], "reason", error) if error.args else error


@pytest.mark.parametrize("url", sorted(URLS))
def test_url_is_reachable(url: str, session: requests.Session) -> None:
    """The URL is not gone: no HTTP 404/410 and its domain still resolves."""
    source = URLS[url]
    try:
        try:
            status = _status(session, url)
        except requests.exceptions.SSLError as error:
            # e.g. servers that omit the intermediate certificate, which browsers
            # fetch themselves but OpenSSL does not: check reachability without TLS
            # verification and only fail if the URL is gone
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", InsecureRequestWarning)
                status = _status(session, url, verify=False)
            if status not in DEAD:
                reason = f"HTTP {status} without TLS verification ({source})"
                pytest.skip(f"{reason}: {_cause(error)}"[:300])
    except requests.RequestException as error:
        cause = _cause(error)
        if isinstance(cause, NameResolutionError):
            pytest.fail(f"{url} (used in {source}): domain does not resolve")
        pytest.skip(f"{type(cause).__name__} ({source}): {cause}"[:300])
    if status in DEAD:
        pytest.fail(f"{url} (used in {source}): HTTP {status}")
    if status >= 400:
        pytest.skip(f"HTTP {status} ({source})")
