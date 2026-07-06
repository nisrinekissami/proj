from pathlib import Path
import streamlit as st
import pandas as pd
from utils import (
    load_raw_export, pareto_level1, pareto_level2,
    plot_pareto_chart, kpi_summary, COL_CATEGORY, COL_ASSET,
)

# Chemin absolu basé sur l'emplacement réel de app.py (évite les erreurs
# de chemin relatif selon le répertoire de travail sur Streamlit Cloud)
APP_DIR = Path(__file__).resolve().parent
LOGO_PATH = APP_DIR / "assets" / "versigent_logo.png"

st.set_page_config(
    page_title="Maintenance Dashboard - Aptiv",
    page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "📊",
    layout="wide",
)

# ---------------------------------------------------------------
# En-tête avec logo Versigent
# ---------------------------------------------------------------
col_logo, col_title = st.columns([1, 5])
with col_logo:
    if LOGO_PATH.exists():
        st.image(str(LOGO_PATH), width=160)
    else:
        st.warning(f"Logo introuvable : {LOGO_PATH.name} (vérifier qu'il est bien poussé dans le dossier assets/ du repo).")
with col_title:
    st.title("Maintenance Downtime Dashboard")
    st.caption("Aptiv Oujda — Analyse Pareto Cutting / Maintenance (Niveau 1 & Niveau 2)")

st.divider()

# ---------------------------------------------------------------
# Import du fichier
# ---------------------------------------------------------------
uploaded_file = st.sidebar.file_uploader(
    "Importer l'export CMMS (RadGridExport.xls / Cutting_Analysis.xlsx / .csv)",
    type=["xls", "xlsx", "csv"],
)
st.sidebar.markdown("---")
st.sidebar.caption(
    "L'app calcule automatiquement :\n"
    "- **Pareto Niveau 1** : downtime par catégorie (Sub Description)\n"
    "- **Pareto Niveau 2** : downtime par équipement, **séparé par catégorie**"
)

if uploaded_file is None:
    st.info("⬅️ Importez un fichier d'export (RadGridExport ou Cutting Analysis) pour lancer l'analyse.")
    st.stop()

try:
    df = load_raw_export(uploaded_file)
except Exception as e:
    st.error(f"Erreur de lecture du fichier : {e}")
    st.stop()

if df.empty:
    st.warning("Aucune donnée exploitable après nettoyage (vérifier les colonnes du fichier).")
    st.stop()

# ---------------------------------------------------------------
# KPIs
# ---------------------------------------------------------------
kpi = kpi_summary(df)
k1, k2, k3, k4 = st.columns(4)
k1.metric("Downtime total (min)", f"{kpi['total_min']:.0f}")
k2.metric("Catégorie la + impactante", kpi["top_categorie"], f"{kpi['top_categorie_min']:.0f} min")
k3.metric("Équipement le + impactant", kpi["top_asset"], f"{kpi['top_asset_min']:.0f} min")
k4.metric("Nb. catégories", kpi["nb_categories"])

st.divider()

# ---------------------------------------------------------------
# Onglets
# ---------------------------------------------------------------
tab1, tab2, tab3 = st.tabs(["📊 Pareto Niveau 1 (par catégorie)", "🔍 Pareto Niveau 2 (par équipement)", "🧾 Données"])

with tab1:
    st.subheader("Pareto Niveau 1 — Downtime par catégorie (Sub Description)")
    p1 = pareto_level1(df)
    st.plotly_chart(
        plot_pareto_chart(p1, COL_CATEGORY, "Downtime total par catégorie"),
        use_container_width=True,
    )
    st.dataframe(p1, use_container_width=True, hide_index=True)

with tab2:
    st.subheader("Pareto Niveau 2 — un graphique séparé par catégorie")
    st.caption("Chaque catégorie a son propre Pareto par équipement — aucun mélange entre catégories.")

    categories = pareto_level1(df)[COL_CATEGORY].tolist()

    view_mode = st.radio("Mode d'affichage", ["Grille (toutes les catégories)", "Une catégorie à la fois"], horizontal=True)

    if view_mode == "Une catégorie à la fois":
        cat_choice = st.selectbox("Choisir une catégorie", categories)
        p2 = pareto_level2(df, cat_choice)
        st.plotly_chart(
            plot_pareto_chart(p2, COL_ASSET, f"Pareto Niveau 2 — {cat_choice}"),
            use_container_width=True,
        )
        st.dataframe(p2, use_container_width=True, hide_index=True)
    else:
        cols = st.columns(2)
        for i, cat in enumerate(categories):
            p2 = pareto_level2(df, cat)
            if p2.empty:
                continue
            with cols[i % 2]:
                st.plotly_chart(
                    plot_pareto_chart(p2, COL_ASSET, f"Pareto Niveau 2 — {cat}"),
                    use_container_width=True,
                )

with tab3:
    st.subheader("Données nettoyées")
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.download_button(
        "Télécharger les données nettoyées (CSV)",
        df.to_csv(index=False).encode("utf-8"),
        file_name="donnees_nettoyees.csv",
        mime="text/csv",
    )
