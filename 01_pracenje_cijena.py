from datetime import datetime
import re
import time
from bs4 import BeautifulSoup
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ULAZNI_FAJL = "linkovi.txt"
PAUZA_SEKUNDI = 1.5

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        " (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8"
    ),
    "Accept-Language": "bs-BA,bs;q=0.9,en;q=0.8",
    "Connection": "keep-alive",
}


def kreiraj_sesiju():
  """Pravi stabilnu sesiju sa automatskim ponavljanjem zahtjeva."""
  sesija = requests.Session()
  ponavljanja = Retry(
      total=3, backoff_factor=1, status_forcelist=[500, 502, 503, 504]
  )
  adapter = HTTPAdapter(max_retries=ponavljanja)
  sesija.mount("https://", adapter)
  sesija.mount("http://", adapter)
  sesija.headers.update(HEADERS)
  return sesija


def ucitaj_linkove(putanja):
  """Čita linkove iz tekstualnog fajla i vraća čistu listu."""
  with open(putanja, "r", encoding="utf-8") as f:
    return [red.strip() for red in f if red.strip()]


def cijena_u_broj(tekst_cijene):
  """Pretvara tekst '1.599,90 KM' u decimalni broj 1599.90."""
  if not tekst_cijene:
    return None
  cisto = (
      tekst_cijene.replace("KM", "").replace(".", "").replace(",", ".").strip()
  )
  try:
    return float(cisto)
  except ValueError:
    return None


def izvuci_podatke_proizvoda(html_tekst, url):
  """Parsira HTML stranice i vraća rječnik sa podacima o artiklu."""
  soup = BeautifulSoup(html_tekst, "html.parser")
  h1 = soup.find("h1")
  naziv = h1.get_text(strip=True) if h1 else "Nepoznat naziv"

  ceo_tekst = soup.get_text(" ", strip=True)

  sifra_match = re.search(r"Šifra:\s*(\d+)", ceo_tekst)
  sifra = sifra_match.group(1) if sifra_match else "-"

  ean_match = re.search(r"EAN\s*(\d{8,14})", ceo_tekst)
  ean = ean_match.group(1) if ean_match else "-"

  sve_cijene = re.findall(r"\d+(?:\.\d+)?,\d{2}\s*KM", ceo_tekst)
  prave_cijene = [
      c for c in sve_cijene if not c.startswith(("0,00", "150,00"))
  ]

  stara_broj = (
      cijena_u_broj(prave_cijene[0]) if len(prave_cijene) > 1 else None
  )
  trenutna_broj = (
      cijena_u_broj(prave_cijene[1])
      if len(prave_cijene) > 1
      else (cijena_u_broj(prave_cijene[0]) if prave_cijene else None)
  )

  if stara_broj and trenutna_broj and stara_broj > trenutna_broj:
    usteda = round(stara_broj - trenutna_broj, 2)
  else:
    usteda = 0.0

  return {
      "Šifra": sifra,
      "EAN": ean,
      "Naziv proizvoda": naziv,
      "Stara cijena (KM)": stara_broj if stara_broj else trenutna_broj,
      "Trenutna cijena (KM)": trenutna_broj,
      "Ušteda (KM)": usteda,
      "Link": url,
  }


def spremi_u_excel(lista_podataka):
  """Spremi prikupljene podatke u Excel fajl sa trenutnim datumom i vremenom."""
  danas = datetime.now().strftime("%Y-%m-%d_%H-%M")
  ime_fajla = f"izvjestaj_cijena_{danas}.xlsx"
  df = pd.DataFrame(lista_podataka)
  df.to_excel(ime_fajla, index=False)
  return ime_fajla


# --- GLAVNI TOK PROGRAMA ---
if __name__ == "__main__":
  linkovi = ucitaj_linkove(ULAZNI_FAJL)
  print(f"Učitano ukupno {len(linkovi)} linkova.\n")

  sesija = kreiraj_sesiju()
  rezultati = []

  for idx, url in enumerate(linkovi, start=1):
    print(f"[{idx}/{len(linkovi)}] Obrada: {url}")
    try:
      odgovor = sesija.get(url, timeout=20)
      odgovor.encoding = "utf-8"
      artikal = izvuci_podatke_proizvoda(odgovor.text, url)
      rezultati.append(artikal)
      print(
          f"   -> {artikal['Naziv proizvoda']} |"
          f" {artikal['Trenutna cijena (KM)']} KM"
      )
    except Exception as greska:
      print(f"   -> Greška: {greska}")

    time.sleep(PAUZA_SEKUNDI)

  if rezultati:
    kreirani_fajl = spremi_u_excel(rezultati)
    print(f"\nUspješno! Izvještaj sačuvan u: {kreirani_fajl}")
