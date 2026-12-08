# AniTrack: Anime Tracker

A dark, anime-styled web app to track the shows you watch. Search any anime, add it to your list in one click, and keep count of every episode.

**Live app:** https://anime-tracker.streamlit.app

![My list](docs/my-list.jpg)

## Features

- **Search any anime.** Live search and a trending feed from the [AniList](https://anilist.co) API, with posters, banners, scores, genres and episode counts filled in for you.
- **One-click tracking.** Add a show from Discover, then press **+1 ep** after each episode.
- **Continue watching.** A banner at the top shows the show you watched most recently and which episode comes next.
- **Stats at a glance.** Shows in your list, watching now, completed, and total episodes watched.
- **Status filters.** Watching, Plan to watch and Completed are worked out from your progress automatically. You can also filter by name.
- **Edit anything.** Episodes watched, total episodes, seasons, your score and the cover image. Shows AniList doesn't have can be added by hand.
- **Secure accounts.** Passwords are hashed with PBKDF2-SHA256 and never stored in plain text. Each username can only be registered once.
- **Cloud sync.** Your list is saved to Firebase Firestore. Large lists are split across documents to stay under Firestore's size limit.
- **Safe rendering.** Everything you type is HTML-escaped before it reaches the page.
- **Demo mode.** Without Firebase credentials, the app still runs and saves data to a local folder.

| Discover | Sign in |
|---|---|
| ![Discover](docs/discover.jpg) | ![Sign in](docs/login.jpg) |

## Tech stack

Python · Streamlit · Firebase Firestore · AniList GraphQL API · custom CSS

## Project structure

```
app.py        Pages and navigation (sign in, My List, Discover, Edit)
auth.py       Password hashing, sign-up and login
storage.py    Firestore access, with a local JSON fallback for demo mode
anilist.py    AniList search and trending queries
ui.py         HTML components: poster cards, banners, stats
styles.css    Theme and layout
```

## Run locally

```bash
git clone https://github.com/sharatrk07/Anime-Tracker.git
cd Anime-Tracker
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The app starts in demo mode. To use Firebase:

1. In the Firebase Console, go to **Project settings → Service accounts → Generate new private key**.
2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill in the values from the downloaded JSON file.
3. Restart the app.

`secrets.toml` is in `.gitignore`, so the key is never committed.

## Deploy on Streamlit Community Cloud

1. Create an app from this repository with `app.py` as the entry point.
2. Under **App settings → Secrets**, paste the contents of your `secrets.toml`.
3. Under **Sharing**, set the app to **Public** so anyone can open it.
