from datetime import datetime
from pathlib import Path
import pandas as pd

# 1. Konfiguracija
ULAZNI_FOLDER = Path("ulazni_exceli")


def pronadji_excel_fajlove(folder):
  """Vraća listu svih .xlsx fajlova u zadatom folderu, ignorišući privremene Excel fajlove (~$)."""
  if not folder.exists():
    folder.mkdir(parents=True)
    return []
  return [
      f for f in folder.glob("*.xlsx") if not f.name.startswith("~$")
  ]


def spoji_tabele(lista_fajlova):
  """Učitava sve Excel fajlove, dodaje izvor i spaja ih u jedan DataFrame."""
  sve_tabele = []

  for putanja in lista_fajlova:
    print(f" -> Učitavam: {putanja.name}")
    try:
      df = pd.read_excel(putanja)
      df["Izvorni fajl"] = putanja.name
      sve_tabele.append(df)
    except Exception as greska:
      print(f"    [Upozorenje] Preskačem '{putanja.name}' zbog greške: {greska}")

  if not sve_tabele:
    return pd.DataFrame()

  master = pd.concat(sve_tabele, ignore_index=True)
  master.dropna(how="all", inplace=True)
  return master


def spremi_master_izvjestaj(df):
  """Snima spojeni DataFrame u novi Excel fajl sa datumom i vremenom."""
  danas = datetime.now().strftime("%Y-%m-%d_%H-%M")
  izlazni_naziv = f"MASTER_IZVJESTAJ_{danas}.xlsx"
  df.to_excel(izlazni_naziv, index=False)
  return izlazni_naziv


# --- GLAVNI TOK PROGRAMA ---
if __name__ == "__main__":
  fajlovi = pronadji_excel_fajlove(ULAZNI_FOLDER)

  if not fajlovi:
    print(
        f"Nema Excel fajlova u folderu '{ULAZNI_FOLDER}'. Ubaci .xlsx fajlove i"
        " pokreni ponovo."
    )
  else:
    print(f"Pronađeno {len(fajlovi)} fajlova. Spajam...\n")
    spojeni_df = spoji_tabele(fajlovi)

    if not spojeni_df.empty:
      kreirani_fajl = spremi_master_izvjestaj(spojeni_df)
      print(
          f"\nUspješno! Spojeno {len(spojeni_df)} redova u '{kreirani_fajl}'."
      )
