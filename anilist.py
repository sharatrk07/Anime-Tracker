"""Anime search and trending lists from the public AniList GraphQL API (no key needed)."""
import requests
import streamlit as st

API = "https://graphql.anilist.co"

_FIELDS = """
  id siteUrl episodes averageScore format seasonYear genres bannerImage
  title { romaji english }
  coverImage { extraLarge large color }
  nextAiringEpisode { episode }
"""

_SEARCH = "query($q:String){Page(perPage:20){media(search:$q,type:ANIME,isAdult:false,sort:SEARCH_MATCH){%s}}}" % _FIELDS
_TRENDING = "query{Page(perPage:20){media(type:ANIME,isAdult:false,sort:TRENDING_DESC){%s}}}" % _FIELDS


def _post(query: str, variables=None) -> list:
    res = requests.post(API, json={"query": query, "variables": variables or {}}, timeout=12)
    res.raise_for_status()
    return res.json()["data"]["Page"]["media"]


def to_item(media: dict) -> dict:
    """Convert an AniList result into a list entry."""
    title = media["title"].get("english") or media["title"].get("romaji") or "Untitled anime"
    episodes = media.get("episodes")
    if not episodes and media.get("nextAiringEpisode"):  # still airing: episodes aired so far
        episodes = max(1, media["nextAiringEpisode"]["episode"] - 1)
    return {
        "anime_name": title,
        "anilist_id": media["id"],
        "site_url": media.get("siteUrl", ""),
        "image_url": (media.get("coverImage") or {}).get("extraLarge") or (media.get("coverImage") or {}).get("large", ""),
        "banner_url": media.get("bannerImage") or "",
        "accent": (media.get("coverImage") or {}).get("color") or "",
        "format": (media.get("format") or "").replace("_", " "),
        "year": media.get("seasonYear") or "",
        "score": round(media["averageScore"] / 10, 1) if media.get("averageScore") else None,
        "genres": media.get("genres", [])[:4],
        "total_episodes": episodes or 12,
        "finished_episodes": 0,
        "seasons": 1,
    }


@st.cache_data(ttl=600, show_spinner=False)
def search(query: str) -> list:
    return [to_item(m) for m in _post(_SEARCH, {"q": query})]


@st.cache_data(ttl=3600, show_spinner=False)
def trending() -> list:
    return [to_item(m) for m in _post(_TRENDING)]
