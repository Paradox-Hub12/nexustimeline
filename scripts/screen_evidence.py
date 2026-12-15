"""Structural evidence gate; human editorial verification remains required."""
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

def validate_claim(claim, root=Path("docs")):
    required = ("claim", "screen_context", "continuity", "spoiler_level",
                "source_urls", "source_access", "verification_status",
                "review_date", "affected_routes")
    assert isinstance(claim, dict) and all(claim.get(k) for k in required), claim
    assert claim["verification_status"] in ("reported_screen_detail", "verified_screen_event"), claim
    assert claim["spoiler_level"] in ("none", "minor", "major"), claim
    date.fromisoformat(claim["review_date"])
    urls = claim["source_urls"]
    assert isinstance(urls, list) and urls and len(set(urls)) == len(urls), claim
    assert all(urlsplit(u).scheme == "https" and urlsplit(u).netloc for u in urls), claim
    access = claim["source_access"]
    assert isinstance(access, str) and access.strip(), claim
    if claim["verification_status"] == "verified_screen_event":
        assert claim.get("verification_method") in ("direct_viewing", "independent_specific_accounts"), claim
        if claim["verification_method"] == "independent_specific_accounts":
            assert len({urlsplit(u).hostname for u in urls}) >= 2, claim
    routes = claim["affected_routes"]
    assert isinstance(routes, list) and routes, claim
    for route in routes:
        assert route.startswith("/") and ".." not in route.split("/"), route
        assert (root / route.strip("/") / "index.html").is_file(), route
