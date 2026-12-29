import json, os, urllib.request, urllib.parse

TOKEN = os.environ["TELEGRAM_TOKEN"].strip()
CHAT_ID = os.environ["CHAT_ID"].strip()
PLIK = "produkty.json"
DOSTEPNE = ("in_stock", "low_on_stock")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

POMOC = (
    "👋 Jak mnie używać:\n\n"
    "/dodaj LINK ROZMIAR – dodaj produkt\n"
    "   np. /dodaj https://www.zara.com/pl/pl/...html 86\n"
    "/lista – co teraz pilnuję\n"
    "/usun NUMER – przestań pilnować (numer z /lista)\n\n"
    "Sprawdzam co ok. 10 minut, więc odpowiadam z opóźnieniem."
)


def wczytaj():
    try:
        with open(PLIK, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"offset": 0, "produkty": []}


def zapisz(stan):
    with open(PLIK, "w", encoding="utf-8") as f:
        json.dump(stan, f, ensure_ascii=False, indent=2)


def telegram(metoda, **parametry):
    dane = urllib.parse.urlencode(parametry).encode()
    url = f"https://api.telegram.org/bot{TOKEN}/{metoda}"
    with urllib.request.urlopen(url, dane, timeout=30) as r:
        return json.load(r)


def wyslij(tekst):
    telegram("sendMessage", chat_id=CHAT_ID, text=tekst, disable_web_page_preview="true")


def pobierz(url):
    req = urllib.request.Request(url.split("?")[0] + "?ajax=true", headers={
        "User-Agent": UA,
        "Accept": "application/json",
        "Accept-Language": "pl-PL,pl;q=0.9",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["product"]


def pasuje(nazwa, rozmiar):
    n, r = nazwa.strip().upper(), rozmiar.strip().upper()
    return n == r or f"({r})" in n or f"({r} CM)" in n


def rozmiary(produkt):
    for kolor in produkt["detail"]["colors"]:
        for s in kolor["sizes"]:
            yield kolor["name"], s


def dodaj(stan, url, rozmiar):
    url = url.split("?")[0]
    nazwa = url
    try:
        produkt = pobierz(url)
        nazwa = produkt.get("name") or url
        nazwy = list(dict.fromkeys(s["name"] for _, s in rozmiary(produkt)))
        if not any(pasuje(n, rozmiar) for n in nazwy):
            wyslij(f"❓ Nie widzę rozmiaru „{rozmiar}”. Rozmiary tego produktu:\n" + "\n".join(nazwy))
            return
    except Exception as e:
        print("Nie udało się sprawdzić produktu:", e)
    stan["produkty"].append({"url": url, "rozmiar": rozmiar, "nazwa": nazwa, "powiadomiono": False})
    wyslij(f"✅ Pilnuję: {nazwa}\nRozmiar:
