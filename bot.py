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
    wyslij(f"✅ Pilnuję: {nazwa}\nRozmiar: {rozmiar}")


def lista(stan):
    if not stan["produkty"]:
        wyslij("Lista jest pusta. Dodaj coś przez /dodaj LINK ROZMIAR")
        return
    linie = [f"{i}. {p['nazwa']} – {p['rozmiar']}" for i, p in enumerate(stan["produkty"], 1)]
    wyslij("🛒 Pilnuję:\n" + "\n".join(linie))


def usun(stan, numer):
    if numer.isdigit() and 1 <= int(numer) <= len(stan["produkty"]):
        p = stan["produkty"].pop(int(numer) - 1)
        wyslij(f"🗑️ Usunięto: {p['nazwa']} – {p['rozmiar']}")
    else:
        wyslij("Nie ma takiego numeru. Sprawdź /lista")


def komendy(stan):
    wynik = telegram("getUpdates", offset=stan["offset"], timeout=0)
    for u in wynik.get("result", []):
        stan["offset"] = u["update_id"] + 1
        msg = u.get("message") or {}
        if str(msg.get("chat", {}).get("id")) != CHAT_ID:
            continue
        czesci = (msg.get("text") or "").split()
        if not czesci:
            continue
        cmd = czesci[0].lower().split("@")[0]
        if cmd.startswith("http"):
            czesci = ["/dodaj"] + czesci
            cmd = "/dodaj"
        if cmd == "/dodaj" and len(czesci) >= 3 and "zara.com" in czesci[1]:
            dodaj(stan, czesci[1], " ".join(czesci[2:]))
        elif cmd == "/lista":
            lista(stan)
        elif cmd == "/usun" and len(czesci) == 2:
            usun(stan, czesci[1])
        else:
            wyslij(POMOC)


def sprawdz(stan):
    for p in stan["produkty"]:
        try:
            produkt = pobierz(p["url"])
        except Exception as e:
            print("Błąd:", p["url"], e)
            continue
        trafienie = None
        for kolor, s in rozmiary(produkt):
            if pasuje(s["name"], p["rozmiar"]) and s.get("availability") in DOSTEPNE:
                trafienie = (kolor, s["name"])
                break
        if trafienie and not p["powiadomiono"]:
            wyslij(f"🛍️ Dostępne!\n{p['nazwa']}\nRozmiar: {trafienie[1]}\nKolor: {trafienie[0]}\n{p['url']}")
            p["powiadomiono"] = True
        elif not trafienie:
            p["powiadomiono"] = False


if __name__ == "__main__":
    stan = wczytaj()
    try:
        komendy(stan)
    except Exception as e:
        print("Błąd Telegrama:", e)
    sprawdz(stan)
    zapisz(stan)
