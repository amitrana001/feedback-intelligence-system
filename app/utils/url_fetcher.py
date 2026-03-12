import logging
from typing import Dict, List, Optional
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

MAX_RESPONSE_BYTES = 100_000
FETCH_TIMEOUT = 10
ALLOWED_SCHEMES = {"http", "https"}


def fetch_url_text(url: str) -> Optional[str]:
    parsed = urlparse(url)
    if parsed.scheme not in ALLOWED_SCHEMES:
        logger.warning("url_fetch_rejected scheme=%s url=%s", parsed.scheme, url)
        return None
    try:
        response = requests.get(
            url,
            timeout=FETCH_TIMEOUT,
            headers={"User-Agent": "FeedbackIntelligenceBot/1.0"},
            stream=True,
        )
        response.raise_for_status()
        content = response.content[:MAX_RESPONSE_BYTES]
        content_type = response.headers.get("content-type", "")
        if "html" in content_type:
            soup = BeautifulSoup(content, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()
            text = soup.get_text(separator="\n", strip=True)
        else:
            text = content.decode("utf-8", errors="replace")
        return text.strip() if text else None
    except Exception as exc:
        logger.warning("url_fetch_failed url=%s error=%s", url, exc)
        return None


def fetch_resources(urls: List[str]) -> List[Dict[str, object]]:
    results = []
    for url in urls:
        url = url.strip()
        if not url:
            continue
        text = fetch_url_text(url)
        results.append(
            {"url": url, "text": text, "success": text is not None}
        )
    return results
