import json, os, urllib.request, urllib.parse

PRODUKTY = [
    {"url": "https://www.zara.com/pl/pl/komplet-2-pizam-jednoczesciowych-z-kwiatami-p01716496.html", "rozmiar": "92 cm"},
]

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
DOSTEPNE = ("in_stock", "low_on_stock")

def pobierz(url):
    req = urllib.request.Request(url + "?ajax=true", headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
        "Accept": "application/json",
        "Accept-Language": "pl-PL,pl;q=0.9",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def wyslij(tekst):
    dane = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": tekst}).encode()
    urllib.request.urlopen(f"https://api.telegram.org/bot{TOKEN}/sendMessage", dane, timeout=30)

for p in PRODUKTY:
    try:
        produkt = pobierz(p["url"])["product"]
    except Exception as e:
        print("Błąd:", p["url"], e)
        continue
    for kolor in produkt["detail"]["colors"]:
        for s in kolor["sizes"]:
            if p["rozmiar"] in s["name"] and s.get("availability") in DOSTEPNE:
                wyslij(f"🛍️ Dostępne!\n{produkt.get('name', '')}\nRozmiar: {s['name']}\nKolor: {kolor['name']}\n{p['url']}")
                print("Wysłano:", s["name"])
