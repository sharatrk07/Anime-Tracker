"""HTML building blocks. All user-provided text is escaped before it reaches the page."""
from html import escape

STATUS_LABEL = {"watching": "Watching", "planned": "Plan to watch", "completed": "Completed"}


def status_of(item: dict) -> str:
    done, total = item.get("finished_episodes", 0), item.get("total_episodes", 0)
    if done == 0:
        return "planned"
    if total and done >= total:
        return "completed"
    return "watching"


def progress_of(item: dict) -> int:
    total = item.get("total_episodes") or 0
    return int(item.get("finished_episodes", 0) * 100 / total) if total else 0


def cover_src(item: dict) -> str:
    """Safe image source: an https URL, or an older uploaded cover stored as base64."""
    url = str(item.get("image_url") or "")
    if url.startswith("https://"):
        return escape(url, quote=True)
    legacy = item.get("image")
    if isinstance(legacy, str) and legacy and all(c.isalnum() or c in "+/=" for c in legacy[:200]):
        return f"data:image/jpeg;base64,{legacy}"
    return ""


def meta_line(item: dict) -> str:
    parts = [str(item.get("format") or ""), str(item.get("year") or "")]
    eps = item.get("total_episodes")
    if eps:
        parts.append(f"{eps} eps")
    return escape(" · ".join(p for p in parts if p))


def card(item: dict, show_progress: bool = True) -> str:
    status = status_of(item)
    src = cover_src(item)
    poster_style = f"background-image:url('{src}')" if src else ""
    score = item.get("score")
    score_html = f'<span class="score">★ {score}</span>' if score else ""
    progress = ""
    if show_progress:
        progress = (
            f'<div class="bar"><div style="width:{progress_of(item)}%"></div></div>'
            f'<div class="eps">{item.get("finished_episodes", 0)} / {item.get("total_episodes", 0)} episodes</div>'
        )
    badge = f'<span class="badge {status}">{STATUS_LABEL[status]}</span>' if show_progress else ""
    initial = escape((item.get("anime_name") or "?")[:1].upper())
    placeholder = "" if src else f'<span class="poster-initial">{initial}</span>'
    name = escape(item.get("anime_name", ""), quote=True)
    # Kept on one line: indented HTML would be shown as a Markdown code block.
    return (
        f'<div class="card"><div class="poster" style="{poster_style}">{placeholder}{badge}{score_html}</div>'
        f'<div class="card-body"><div class="title" title="{name}">{name}</div>'
        f'<div class="meta">{meta_line(item)}</div>{progress}</div></div>'
    )


def stat(value, label: str, icon: str) -> str:
    return f'<div class="stat"><span class="stat-icon">{icon}</span><div><div class="stat-value">{escape(str(value))}</div><div class="stat-label">{escape(label)}</div></div></div>'


def hero(item: dict, eyebrow: str, subtitle: str) -> str:
    banner = str(item.get("banner_url") or "")
    bg = escape(banner, quote=True) if banner.startswith("https://") else cover_src(item)
    genres = "".join(f'<span class="chip">{escape(g)}</span>' for g in item.get("genres", []))
    return (
        f'<div class="hero" style="background-image:url(\'{bg}\')"><div class="hero-shade"></div>'
        f'<div class="hero-content"><div class="eyebrow">{escape(eyebrow)}</div>'
        f'<div class="hero-title">{escape(item.get("anime_name", ""))}</div>'
        f'<div class="hero-sub">{escape(subtitle)}</div><div class="chips">{genres}</div></div></div>'
    )


def brand() -> str:
    return '<div class="brand"><span class="brand-mark">▶</span><b>Ani<span>Track</span></b></div>'


def section_title(text: str, count=None) -> str:
    badge = f'<span class="count">{count}</span>' if count is not None else ""
    return f'<h2 class="section-title">{escape(text)}{badge}</h2>'
