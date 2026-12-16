from datetime import datetime
import importlib
import io
from pathlib import Path
import pandas as pd
import streamlit as st

scraper = importlib.import_module("01_pracenje_cijena")
BAZA_HISTORIJE = Path("historija_cijena.csv")

st.set_page_config(
    page_title="PriceWatch Pro | Poslovna Analitika",
    page_icon="📊",
    layout="wide",
)

# --- TAMNOPLAVA TEMA SA ZLATNIM DETALJIMA ---
st.markdown(
    """
    <style>
    [data-testid="stAppViewContainer"], .stApp, [data-testid="stHeader"] {
        background-color: #0A192F !important;
        color: #E6F1FF !important;
    }
    [data-testid="stSidebar"] {
        background-color: #112240 !important;
        border-right: 1px solid #233554;
    }
    h1, h2, h3, p, label, .stMarkdown {
        color: #E6F1FF !important;
    }
    div[data-testid="stMetric"] {
        background-color: #112240 !important;
        border: 1px solid #233554;
        border-left: 5px solid #F59E0B;
        padding: 15px 20px;
        border-radius: 10px;
    }
    div[data-testid="stMetricValue"] {
        color: #FBBF24 !important;
        font-weight: 700;
    }
    textarea, input {
        background-color: #112240 !important;
        color: #E6F1FF !important;
        border: 1px solid #233554 !important;
    }
    .stButton > button, .stDownloadButton > button {
        background: linear-gradient(90deg, #1E40AF 0%, #2563EB 100%) !important;
        color: #FFFFFF !important;
        border: 1px solid #F59E0B !important;
        border-radius: 8px;
        font-weight: 600;
    }
    </style>
""",
    unsafe_allow_html=True,
)


def sacuvaj_u_historiju(df_novi):
  """Dopisuje novo mjerenje u CSV bazu sa tačnim datumom i satom."""
  kopija = df_novi[
      ["Šifra", "Naziv proizvoda", "Trenutna cijena (KM)"]
  ].copy()
  kopija["Datum mjerenja"] = datetime.now().strftime("%Y-%m-%d %H:%M")

  if BAZA_HISTORIJE.exists():
    stari_df = pd.read_csv(BAZA_HISTORIJE)
    ukupno = pd.concat([stari_df, kopija], ignore_index=True)
  else:
    ukupno = kopija

  ukupno.to_csv(BAZA_HISTORIJE, index=False)


# --- 1. EKRAN ZA PRIJAVU ---
ISPRAVNA_LOZINKA = "sarajevo2026"

if "prijavljen" not in st.session_state:
  st.session_state["prijavljen"] = False

if not st.session_state["prijavljen"]:
  st.markdown("## 🔒 Prijava u sistem — PriceWatch Pro")
  st.write("Unesite pristupnu lozinku koju ste dobili od administratora.")

  unos_lozinke = st.text_input("Pristupna lozinka:", type="password")

  if st.button("Prijavi se"):
    if unos_lozinke == ISPRAVNA_LOZINKA:
      st.session_state["prijavljen"] = True
      st.rerun()
    else:
      st.error("❌ Pogrešna lozinka! Pokušajte ponovo.")

  st.stop()

# ==============================================================================
# GLAVNI SADRŽAJ NAKON PRIJAVE
# ==============================================================================

with st.sidebar:
  st.markdown("## ⚡ PriceWatch Pro")
  st.caption("Sistem za praćenje cijena i automatizaciju izvještaja")
  st.divider()

  naziv_firme = st.text_input(
      "Naziv klijenta / firme:", value="Moja Kompanija d.o.o."
  )
  st.divider()

  st.markdown("### 🎯 Strategija formiranja cijena")
  popust_ispod_konkurencije = st.slider(
      "Budi jeftiniji od konkurencije za (KM):",
      min_value=1.0,
      max_value=50.0,
      value=10.0,
      step=1.0,
  )
  ciljana_marza = st.slider(
      "Ciljana marža klijenta (%):",
      min_value=5,
      max_value=50,
      value=20,
      step=1,
  )

  st.divider()
  if st.button("🚪 Odjavi se"):
    st.session_state["prijavljen"] = False
    st.rerun()

st.title(f"📊 {naziv_firme} — Analitika i Automatizacija")
st.markdown(
    "Centralna kontrolna tabla za **praćenje konkurencije**, **historiju"
    " cijena** i **obradu Excela**."
)

tab1, tab2, tab3 = st.tabs([
    "🔍 Praćenje cijena i kalkulator",
    "📈 Historija kretanja cijena",
    "📁 Spajanje Excel izvještaja",
])

# --- KARTICA 1: PRAĆENJE CIJENA + KALKULATOR ---
with tab1:
  try:
    with open("linkovi.txt", "r", encoding="utf-8") as f:
      pocetni_linkovi = f.read()
  except FileNotFoundError:
    pocetni_linkovi = ""

  linkovi_unos = st.text_area(
      "Unesite linkove proizvoda za analizu (svaki u novi red):",
      value=pocetni_linkovi,
      height=115,
  )

  if st.button("🚀 Pokreni analizu i spremi u bazu"):
    lista_urlova = [
        red.strip() for red in linkovi_unos.splitlines() if red.strip()
    ]

    if not lista_urlova:
      st.warning("Unesite barem jedan link proizvoda.")
    else:
      sesija = scraper.kreiraj_sesiju()
      rezultati = []

      with st.spinner(
          f"Analiziram {len(lista_urlova)} artikala na web shopu..."
      ):
        for url in lista_urlova:
          try:
            odg = sesija.get(url, timeout=15)
            odg.encoding = "utf-8"
            rezultati.append(scraper.izvuci_podatke_proizvoda(odg.text, url))
          except Exception as greska:
            st.error(f"Greška za {url}: {greska}")

      if rezultati:
        df = pd.DataFrame(rezultati)
        df["Naša preporučena cijena (KM)"] = (
            df["Trenutna cijena (KM)"] - popust_ispod_konkurencije
        ).round(2)
        df["Maks. nabavna cijena za maržu (KM)"] = (
            df["Naša preporučena cijena (KM)"] / (1 + ciljana_marza / 100)
        ).round(2)

        # Automatsko spremanje u bazu historije
        sacuvaj_u_historiju(df)

        st.markdown("### 📈 Ključni pokazatelji (KPI)")
        k1, k2, k3 = st.columns(3)
        k1.metric("📦 Ukupno artikala", f"{len(df)} kom")
        k2.metric(
            "💰 Prosječna cijena konkurencije",
            f"{df['Trenutna cijena (KM)'].mean():.2f} KM",
        )
        k3.metric(
            "🎯 Naša prosječna preporučena cijena",
            f"{df['Naša preporučena cijena (KM)'].mean():.2f} KM",
        )

        st.divider()

        kol_tabela, kol_graf = st.columns([1.5, 1])

        with kol_tabela:
          st.subheader("Cjenovnik i kalkulacija marže")
          st.dataframe(df, use_container_width=True)

        with kol_graf:
          st.subheader("Konkurencija vs. Naša preporuka (KM)")
          graf_df = df.set_index("Naziv proizvoda")[
              ["Trenutna cijena (KM)", "Naša preporučena cijena (KM)"]
          ]
          st.bar_chart(graf_df, color=["#3B82F6", "#F59E0B"])

        excel_memorija = io.BytesIO()
        df.to_excel(excel_memorija, index=False)
        danas = datetime.now().strftime("%Y-%m-%d")

        st.download_button(
            label="📥 Preuzmi kompletan Excel sa preporučenim cijenama",
            data=excel_memorija.getvalue(),
            file_name=f"strategija_cijena_{danas}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

# --- KARTICA 2: HISTORIJA KRETANJA CIJENA ---
with tab2:
  st.subheader("Praćenje promjena cijena kroz vrijeme")

  if not BAZA_HISTORIJE.exists():
    st.info(
        "Baza historije je trenutno prazna. Pokrenite analizu u prvoj kartici"
        " da zabilježite prvo mjerenje."
    )
  else:
    hist_df = pd.read_csv(BAZA_HISTORIJE)
    svi_artikli = hist_df["Naziv proizvoda"].unique().tolist()

    odabrani_artikal = st.selectbox(
        "Izaberite proizvod za prikaz grafikona kroz vrijeme:", svi_artikli
    )
    filtrirano = hist_df[hist_df["Naziv proizvoda"] == odabrani_artikal]

    st.line_chart(
        filtrirano.set_index("Datum mjerenja")["Trenutna cijena (KM)"],
        color="#F59E0B",
    )
    st.dataframe(filtrirano, use_container_width=True)

# --- KARTICA 3: SPAJANJE EXCELA ---
with tab3:
  st.subheader("Spajanje više Excel (.xlsx) tabela u jedan master dokument")

  ucitani_fajlovi = st.file_uploader(
      "Prevucite mišem ili odaberite Excel fajlove sa računara:",
      type=["xlsx"],
      accept_multiple_files=True,
  )

  if ucitani_fajlovi:
    if st.button("🔗 Spoji odabrane fajlove"):
      sve_tabele = []
      for fajl in ucitani_fajlovi:
        df_temp = pd.read_excel(fajl)
        df_temp["Izvorni fajl"] = fajl.name
        sve_tabele.append(df_temp)

      master_df = pd.concat(sve_tabele, ignore_index=True)
      master_df.dropna(how="all", inplace=True)

      m1, m2 = st.columns(2)
      m1.metric("📁 Spojeno fajlova", f"{len(ucitani_fajlovi)}")
      m2.metric("📑 Ukupno redova", f"{len(master_df)}")

      st.dataframe(master_df, use_container_width=True)

      master_memorija = io.BytesIO()
      master_df.to_excel(master_memorija, index=False)
      danas = datetime.now().strftime("%Y-%m-%d")

      st.download_button(
          label="📥 Preuzmi MASTER Excel izvještaj (.xlsx)",
          data=master_memorija.getvalue(),
          file_name=f"MASTER_IZVJESTAJ_{danas}.xlsx",
          mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      )
