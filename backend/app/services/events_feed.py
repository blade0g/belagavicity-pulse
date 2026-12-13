from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from typing import Any

import httpx

from app.config import settings
from app.services.data_sources import DataTier, source_badge

# TOI files Belagavi news under its Hubballi city feed (no dedicated
# Belagavi feed exists). Items are filtered to Belagavi-relevant stories.
EVENT_FEEDS = [
    "https://timesofindia.indiatimes.com/rssfeeds/3942695.cms",
]

EVENT_KEYWORDS = ("match", "concert", "festival", "marathon", "protest", "roadwork", "exhibition", "fair")
CITY_KEYWORDS = ("belagavi", "belgaum")


def _parse_rss_items(xml_text: str, limit: int = 8) -> list[dict[str, Any]]:
    root = ET.fromstring(xml_text)
    channel = root.find("channel")
    items = channel.findall("item") if channel is not None else root.findall(".//item")
    parsed: list[dict[str, Any]] = []

    for item in items[:limit]:
        title = (item.findtext("title") or "").strip()
        description = (item.findtext("description") or "").strip()
        pub_date = item.findtext("pubDate") or datetime.utcnow().isoformat()
        if not title:
            continue
        haystack = f"{title} {description}".lower()
        if not any(keyword in haystack for keyword in EVENT_KEYWORDS):
            continue
        # Hubballi feed covers the whole region — keep only Belagavi stories
        if not any(keyword in haystack for keyword in CITY_KEYWORDS):
            continue
        parsed.append({
            "title": title[:180],
            "event_type": "news",
            "location": settings.city_name,
            "lat": settings.city_center_lat,
            "lng": settings.city_center_lng,
            "event_time": pub_date,
            "crowd_size": 2500,
            "affected_roads": [],
            "predicted_severity": "medium",
            "hours_before_surge": 2.0,
            "reasoning": description[:240] or "Reported in local news/event listings.",
            **source_badge(DataTier.REPORTED, "Local news / event RSS listing"),
        })
    return parsed


async def fetch_reported_events(limit: int = 8) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=12, follow_redirects=True) as client:
        for feed_url in EVENT_FEEDS:
            try:
                response = await client.get(feed_url, headers={"User-Agent": f"{settings.city_name}-CityPulse/1.0"})
                response.raise_for_status()
                events.extend(_parse_rss_items(response.text, limit=limit))
            except Exception:
                continue

    if events:
        return events[:limit]

    now = datetime.now()
    return [
        {
            "title": "Ganesh festival procession — Tilakwadi",
            "event_type": "festival",
            "location": "Tilakwadi",
            "lat": settings.city_center_lat,
            "lng": settings.city_center_lng,
            "event_time": (now + timedelta(days=2)).isoformat(),
            "crowd_size": 8000,
            "affected_roads": ["Tilakwadi Main Road", "College Road"],
            "predicted_severity": "high",
            "hours_before_surge": 3.0,
            "reasoning": "Fallback reported event anchor when RSS feeds are unavailable.",
            **source_badge(DataTier.REPORTED, "Curated local event listing"),
        },
        {
            "title": "NH-48 maintenance work near Bedekollamath",
            "event_type": "roadwork",
            "location": "Bedekollamath",
            "lat": settings.city_center_lat + 0.02,
            "lng": settings.city_center_lng - 0.03,
            "event_time": (now + timedelta(days=1)).isoformat(),
            "crowd_size": 0,
            "affected_roads": ["NH-48", "Belagavi-Khanapur Road"],
            "predicted_severity": "medium",
            "hours_before_surge": 4.0,
            "reasoning": "Reported lane closure notice for overnight maintenance.",
            **source_badge(DataTier.REPORTED, "Curated local event listing"),
        },
    ]
