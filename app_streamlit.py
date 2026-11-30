"""UI Streamlit minimalis: bandingkan TF-IDF vs BM25 berdampingan.  streamlit run app.py"""
import time

import pandas as pd
import streamlit as st

import config
from src.indexer import InvertedIndex
from src.retrieval import BM25, TFIDF, snippet

st.set_page_config(page_title="TumbuhCari", page_icon="🌱", layout="wide")

st.markdown(
    """
    <style>
    :root {
        --ink: #263d36;
        --muted: #718079;
        --sage: #527b68;
        --sage-soft: #e7f0e9;
        --peach: #f4c7b5;
        --cream: #fbf8f2;
        --line: #e8e8df;
    }

    [data-testid="stAppViewContainer"] {
        background:
            radial-gradient(ellipse at 92% 3%, rgba(244, 199, 181, 0.24), transparent 25rem),
            var(--cream);
        color: var(--ink);
    }
    [data-testid="stHeader"] { background: transparent; }
    section.main > div.block-container {
        max-width: 1160px;
        padding: 2rem 2rem 4rem;
    }
    h1, h2, h3, p, label { color: var(--ink); }
    h1, h2, h3 { letter-spacing: -0.035em; }

    .brand-bar {
        display: flex;
        align-items: center;
        gap: 0.7rem;
        margin-bottom: 2.2rem;
        color: var(--ink);
        font-size: 1.05rem;
        font-weight: 750;
        letter-spacing: -0.03em;
    }
    .brand-mark {
        display: grid;
        width: 2.35rem;
        height: 2.35rem;
        place-items: center;
        border-radius: 0.85rem;
        background: var(--sage-soft);
        font-size: 1.25rem;
    }
    .hero-kicker {
        margin: 0 0 0.6rem;
        color: var(--sage);
        font-size: 0.76rem;
        font-weight: 750;
        letter-spacing: 0.13em;
        text-transform: uppercase;
    }
    .hero-title {
        max-width: 760px;
        margin: 0;
        color: var(--ink);
        font-size: clamp(2.2rem, 5vw, 3.65rem);
        font-weight: 750;
        letter-spacing: -0.065em;
        line-height: 1.08;
    }
    .hero-title span { color: var(--sage); }
    .hero-copy {
        max-width: 620px;
        margin: 1rem 0 1.7rem;
        color: var(--muted);
        font-size: 1.05rem;
        line-height: 1.7;
    }
    [data-testid="stMetric"] {
        padding: 1rem 1.15rem;
        border: 1px solid var(--line);
        border-radius: 1rem;
        background: rgba(255, 255, 255, 0.72);
    }
    [data-testid="stMetricLabel"] { color: var(--muted); }
    [data-testid="stMetricValue"] { color: var(--sage); }
    [data-testid="stTabs"] { margin-top: 1.8rem; }
    [data-testid="stTabs"] [role="tablist"] {
        gap: 0.5rem;
        border-bottom: 1px solid var(--line);
    }
    [data-testid="stTabs"] button[role="tab"] {
        color: var(--muted);
        font-weight: 650;
    }
    [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        color: var(--sage);
    }
    [data-testid="stTextInput"] input {
        min-height: 3rem;
        border-color: #dce4dc;
        border-radius: 0.8rem;
        background: #fff;
    }
    [data-testid="stTextInput"] input:focus {
        border-color: var(--sage);
        box-shadow: 0 0 0 1px var(--sage);
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        border-color: var(--line);
        border-radius: 1rem;
        background: rgba(255, 255, 255, 0.74);
    }
    [data-testid="stMarkdownContainer"] a {
        color: var(--sage);
        font-weight: 650;
        text-decoration-color: rgba(82, 123, 104, 0.35);
        text-underline-offset: 3px;
    }
    [data-testid="stMarkdownContainer"] a:hover { color: #355844; }
    #MainMenu, footer { visibility: hidden; }

    @media (max-width: 700px) {
        section.main > div.block-container { padding: 1.25rem 1rem 3rem; }
        .brand-bar { margin-bottom: 1.6rem; }
        .hero-copy { font-size: 0.98rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def load():
    idx = InvertedIndex.load()
    return idx, TFIDF(idx), BM25(idx)


if not config.INDEX_FILE.exists():
    st.error("Indeks belum ada. Jalankan `python run.py crawl` lalu `python run.py index`.")
    st.stop()

idx, tfidf, bm25 = load()

st.markdown(
    """
    <div class="brand-bar"><span class="brand-mark">🌱</span>TumbuhCari</div>
    <p class="hero-kicker">Ruang hangat untuk belajar bersama</p>
    <h1 class="hero-title">Temukan jawaban untuk<br><span>tumbuh kembang si kecil.</span></h1>
    <p class="hero-copy">
        Cari informasi parenting dan kesehatan anak dari berbagai sumber tepercaya.
        Temani setiap langkah kecil dengan pengetahuan yang tepat.
    </p>
    """,
    unsafe_allow_html=True,
)

metric_docs, metric_terms, metric_methods = st.columns(3)
metric_docs.metric("Artikel terindeks", f"{idx.N:,}")
metric_terms.metric("Kata kunci", f"{len(idx.postings):,}")
metric_methods.metric("Metode pencarian", "2 metode")

tab_search, tab_eval = st.tabs(["🔎  Pencarian", "📊  Evaluasi"])

with tab_search:
    with st.container(border=True):
        st.subheader("Apa yang ingin Anda cari?")
        st.caption("Coba topik seperti MPASI, tidur bayi, atau cara menghadapi tantrum.")
        search_col, count_col = st.columns([4, 1])
        with search_col:
            query = st.text_input(
                "Topik pencarian",
                placeholder="Contoh: cara mengatasi anak tantrum",
                label_visibility="collapsed",
            )
        with count_col:
            k = st.slider("Jumlah hasil", 3, 20, 10)

    if query.strip():
        outputs = {}
        cols = st.columns(2)
        for col, eng in zip(cols, (bm25, tfidf)):
            t0 = time.perf_counter()
            res = eng.search(query, k)
            ms = (time.perf_counter() - t0) * 1000
            outputs[eng.name] = [d for d, _ in res]
            with col:
                st.subheader(eng.name)
                st.caption(f"{len(res)} hasil · {ms:.1f} ms")
                if not res:
                    st.info("Belum ada artikel yang cocok. Coba gunakan kata kunci lain.")
                for rank, (d, score) in enumerate(res, 1):
                    doc = idx.docs[d]
                    title = doc["title"].replace("[", "(").replace("]", ")")
                    with st.container(border=True):
                        st.markdown(f"**{rank}. [{title}]({doc['url']})**")
                        st.caption(f"{doc['source']} · skor relevansi {score:.3f}")
                        st.markdown(snippet(doc["text"], query))
        a, b = (set(v) for v in outputs.values())
        st.info(
            f"Kedua metode menemukan {len(a & b)} artikel yang sama "
            f"pada {k} hasil teratas."
        )
    else:
        st.markdown(
            """
            <div style="padding: 1.1rem 0.2rem; color: #718079;">
                <strong style="color: #527b68;">Mulai dari rasa ingin tahu.</strong>
                <span> Masukkan pertanyaan di atas untuk menemukan bacaan yang relevan.</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

with tab_eval:
    if config.RESULTS_SUMMARY.exists():
        summary = pd.read_csv(config.RESULTS_SUMMARY, index_col=0)
        st.subheader("Rata-rata metrik")
        st.dataframe(summary.round(4), width="stretch")
        st.bar_chart(summary.T)
        if config.RESULTS_PER_QUERY.exists():
            st.subheader("Per kueri")
            st.dataframe(pd.read_csv(config.RESULTS_PER_QUERY).round(4), width="stretch")
    else:
        st.write("Belum ada hasil evaluasi. Jalankan `python run.py eval`.")
