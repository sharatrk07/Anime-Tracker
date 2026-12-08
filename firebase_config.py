"""Firestore connection. Credentials come from Streamlit secrets, never from the code."""
import firebase_admin
import streamlit as st
from firebase_admin import credentials, firestore


def _init_db():
    if "firebase" not in st.secrets:
        st.error(
            "Firebase credentials are missing. Add your service-account key to "
            "`.streamlit/secrets.toml` (local) or the app's Secrets settings (Streamlit Cloud)."
        )
        st.stop()
    if not firebase_admin._apps:
        firebase_admin.initialize_app(credentials.Certificate(dict(st.secrets["firebase"])))
    return firestore.client()


db = _init_db()
