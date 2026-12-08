"""AniTrack: keep track of the anime you watch."""
import time
from pathlib import Path

import streamlit as st

import anilist
import auth
import storage
import ui

st.set_page_config(page_title="AniTrack", page_icon="▶", layout="wide")
st.markdown(f"<style>{(Path(__file__).parent / 'styles.css').read_text()}</style>", unsafe_allow_html=True)

db, IS_LOCAL = storage.get_db()

for key, default in {"user": None, "anime": [], "view": "My List", "editing": None}.items():
    st.session_state.setdefault(key, default)
S = st.session_state


# ---------------------------------------------------------------- helpers
def save() -> None:
    try:
        storage.save_list(db, S.user, S.anime)
    except Exception as exc:  # network or permission problems should not crash the page
        st.error(f"Could not save your list: {exc}")


def safe_trending() -> list:
    try:
        return anilist.trending()
    except Exception:
        return []


def in_list(item: dict) -> bool:
    ids = {x.get("anilist_id") for x in S.anime if x.get("anilist_id")}
    names = {x["anime_name"].strip().lower() for x in S.anime}
    return item.get("anilist_id") in ids or item["anime_name"].strip().lower() in names


def add_item(item: dict) -> None:
    S.anime.insert(0, storage.normalize({**item, "added_at": time.time(), "touched_at": time.time()}))
    save()


def html(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


# ---------------------------------------------------------------- auth page
def auth_page() -> None:
    html(f'<div class="auth-hero">{ui.brand()}</div>')
    html('<div class="auth-hero"><div class="auth-title">Your anime,<br><span class="grad">all in one list.</span></div>'
         "<p>Search any show, track every episode and pick up right where you left off.</p></div>")
    posters = [ui.cover_src(x) for x in safe_trending()[:9]]
    if posters:
        html('<div class="poster-strip">' + "".join(f'<img src="{p}" alt="">' for p in posters if p) + "</div>")

    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        if IS_LOCAL:
            html('<div class="demo-banner">Demo mode: data is saved on this machine only.</div>')
        login_tab, signup_tab = st.tabs(["Log in", "Sign up"])
        with login_tab, st.form("login"):
            username = st.text_input("Username").strip()
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Log in", type="primary", use_container_width=True):
                ok, msg = auth.login(db, username, password)
                if ok:
                    S.user, S.anime = username, storage.load_list(db, username)
                    st.rerun()
                st.error(msg)
        with signup_tab, st.form("signup"):
            username = st.text_input("Choose a username").strip()
            password = st.text_input("Password", type="password", key="pw1")
            confirm = st.text_input("Confirm password", type="password", key="pw2")
            if st.form_submit_button("Create account", type="primary", use_container_width=True):
                error = auth.validate_new_account(username, password, confirm)
                ok, msg = (False, error) if error else auth.signup(db, username, password)
                if ok:
                    S.user, S.anime = username, storage.load_list(db, username)  # keeps a list saved before passwords existed
                    st.rerun()
                st.error(msg)


# ---------------------------------------------------------------- top bar
def top_bar() -> None:
    left, mid, right = st.columns([1.2, 2, 1.2], vertical_alignment="center")
    with left:
        html(ui.brand())
    with mid:
        view = st.segmented_control("View", ["My List", "Discover"], default=S.view, label_visibility="collapsed")
        if view and view != S.view:
            S.view, S.editing = view, None
            st.rerun()
    with right:
        with st.popover(f"👤 {S.user}", use_container_width=True):
            st.caption(f"{len(S.anime)} anime in your list")
            if st.button("Log out", use_container_width=True):
                S.user, S.anime, S.editing, S.view = None, [], None, "My List"
                st.rerun()
    if IS_LOCAL:
        html('<div class="demo-banner">Demo mode: Firebase is not configured, so your list is saved on this machine only.</div>')


# ---------------------------------------------------------------- my list
def stats_row(items: list) -> None:
    status = [ui.status_of(x) for x in items]
    watched = sum(x["finished_episodes"] for x in items)
    html('<div class="stats">'
         + ui.stat(len(items), "Anime in list", "📚")
         + ui.stat(status.count("watching"), "Watching now", "▶️")
         + ui.stat(status.count("completed"), "Completed", "🏆")
         + ui.stat(f"{watched:,}", "Episodes watched", "🎬")
         + "</div>")


def continue_watching(items: list) -> None:
    watching = [x for x in items if ui.status_of(x) == "watching"]
    if not watching:
        return
    item = max(watching, key=lambda x: x.get("touched_at", 0))
    left = item["total_episodes"] - item["finished_episodes"]
    html(ui.hero(item, "Continue watching",
                 f"Episode {item['finished_episodes'] + 1} is next · {left} episode{'s' if left != 1 else ''} left"))


def episode_up(index: int) -> None:
    item = S.anime[index]
    if item["finished_episodes"] < item["total_episodes"]:
        item["finished_episodes"] += 1
        item["touched_at"] = time.time()
        save()


def my_list_page() -> None:
    items = S.anime
    if not items:
        html('<div class="empty"><h3>Your list is empty</h3><p>Find something to watch in Discover.</p></div>')
        st.write("")
        if st.button("Browse trending anime", type="primary"):
            S.view = "Discover"
            st.rerun()
        return

    stats_row(items)
    continue_watching(items)

    counts = {k: sum(ui.status_of(x) == k for x in items) for k in ui.STATUS_LABEL}
    options = {f"All ({len(items)})": None} | {f"{ui.STATUS_LABEL[k]} ({n})": k for k, n in counts.items()}
    f_col, q_col = st.columns([3, 1.2], vertical_alignment="bottom")
    with f_col:
        choice = st.segmented_control("Filter", list(options), default=list(options)[0], label_visibility="collapsed")
    with q_col:
        query = st.text_input("Filter by name", placeholder="🔎 Filter by name", label_visibility="collapsed").strip().lower()
    wanted = options.get(choice)

    shown = [(i, x) for i, x in enumerate(items)
             if (wanted is None or ui.status_of(x) == wanted) and query in x["anime_name"].lower()]
    html(ui.section_title("My list", len(shown)))
    if not shown:
        st.info("Nothing matches this filter.")
    cols = st.columns(5)
    for n, (i, item) in enumerate(shown):
        with cols[n % 5]:
            html(ui.card(item))
            a, b = st.columns(2)
            done = item["finished_episodes"] >= item["total_episodes"]
            a.button("+1 ep", key=f"up{i}", on_click=episode_up, args=(i,), disabled=done, use_container_width=True)
            if b.button("Edit", key=f"ed{i}", use_container_width=True):
                S.editing = i
                st.rerun()


# ---------------------------------------------------------------- edit
def edit_page() -> None:
    i = S.editing
    if i is None or i >= len(S.anime):
        S.editing = None
        st.rerun()
    item = S.anime[i]
    if st.button("← Back to my list"):
        S.editing = None
        st.rerun()

    poster_col, form_col = st.columns([1, 2.4], gap="large")
    with poster_col:
        src = ui.cover_src(item)
        if src:
            html(f'<img class="big-poster" src="{src}" alt="">')
        else:
            html(ui.card(item, show_progress=False))
        if str(item.get("site_url", "")).startswith("https://anilist.co/"):
            st.link_button("View on AniList", item["site_url"], use_container_width=True)

    with form_col:
        html(ui.section_title(item["anime_name"]))
        st.caption(ui.meta_line(item) or "Added manually")
        with st.form("edit"):
            name = st.text_input("Title", item["anime_name"])
            c1, c2, c3 = st.columns(3)
            done = c1.number_input("Episodes watched", 0, 5000, item["finished_episodes"])
            total = c2.number_input("Total episodes", 1, 5000, max(1, item["total_episodes"]))
            seasons = c3.number_input("Seasons", 1, 100, max(1, item["seasons"]))
            score = st.slider("Score", 0.0, 10.0, float(item.get("score") or 0), 0.5, help="0 means not rated")
            cover = st.text_input("Cover image URL (https)", item.get("image_url", ""))
            if st.form_submit_button("Save changes", type="primary"):
                if cover and not cover.startswith("https://"):
                    st.error("The cover URL must start with https://")
                else:
                    item.update(anime_name=name.strip() or item["anime_name"], total_episodes=int(total),
                                finished_episodes=min(int(done), int(total)), seasons=int(seasons),
                                score=score or None, image_url=cover, touched_at=time.time())
                    S.anime[i] = storage.normalize(item)
                    save()
                    st.success("Saved.")
        with st.expander("Remove from list"):
            if st.button(f"Remove {item['anime_name']}", type="primary"):
                S.anime.pop(i)
                S.editing = None
                save()
                st.rerun()


# ---------------------------------------------------------------- discover
def discover_page() -> None:
    query = st.text_input("Search anime", placeholder="🔎 Search any anime, e.g. Frieren, One Piece, Jujutsu Kaisen",
                          label_visibility="collapsed").strip()
    try:
        results = anilist.search(query) if query else anilist.trending()
        error = None
    except Exception:
        results, error = [], "Anime search is unavailable right now. You can still add a show manually below."

    if not query and results:
        top = results[0]
        html(ui.hero(top, "#1 trending now", f"{ui.meta_line(top)} · ★ {top.get('score') or '–'}"))

    html(ui.section_title(f'Results for "{query}"' if query else "Trending this season", len(results)))
    if error:
        st.warning(error)
    elif not results:
        st.info("No anime found. Try another title or add it manually below.")

    cols = st.columns(5)
    for n, item in enumerate(results):
        with cols[n % 5]:
            html(ui.card(item, show_progress=False))
            if in_list(item):
                st.button("✓ In your list", key=f"in{n}", disabled=True, use_container_width=True)
            elif st.button("+ Add to list", key=f"add{n}", type="primary", use_container_width=True):
                add_item(item)
                st.toast(f"Added {item['anime_name']}")
                st.rerun()

    with st.expander("Can't find it? Add an anime manually"):
        with st.form("manual", clear_on_submit=True):
            name = st.text_input("Title")
            c1, c2, c3 = st.columns(3)
            total = c1.number_input("Total episodes", 1, 5000, 12)
            done = c2.number_input("Episodes watched", 0, 5000, 0)
            seasons = c3.number_input("Seasons", 1, 100, 1)
            cover = st.text_input("Cover image URL (optional, https)")
            if st.form_submit_button("Add to list", type="primary"):
                if not name.strip():
                    st.error("Enter a title.")
                elif cover and not cover.startswith("https://"):
                    st.error("The cover URL must start with https://")
                else:
                    add_item({"anime_name": name.strip(), "total_episodes": int(total),
                              "finished_episodes": min(int(done), int(total)), "seasons": int(seasons), "image_url": cover})
                    st.success(f"Added {name.strip()}.")


# ---------------------------------------------------------------- router
if not S.user:
    auth_page()
else:
    top_bar()
    if S.editing is not None:
        edit_page()
    elif S.view == "Discover":
        discover_page()
    else:
        my_list_page()
