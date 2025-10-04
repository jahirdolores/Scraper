from playwright.sync_api import sync_playwright
import json
import csv
import re
import sys
from datetime import datetime
from pathlib import Path
from time import sleep

BASE_WEB = "https://www.farmaciasanpablo.com.mx"
API_HOST = "https://api.farmaciasanpablo.com.mx"
SITE_ID = "fsp"
PREFIX = "/rest/v2"
CURR = "MXN"
LANG = "es_MX"

COMMON_HEADERS = {
    "Accept": "application/json",
    "Accept-Language": "es-MX,es;q=0.9",
    "Origin": BASE_WEB,
    "Referer": BASE_WEB + "/",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "X-Requested-With": "XMLHttpRequest",
}
# Utility functions
def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def num(x):
    if x is None or isinstance(x, bool):
        return None
    try:
        if isinstance(x, (int, float)):
            return float(x)
        m = re.search(r"([\d.,]+)", str(x))
        return float(m.group(1).replace(",", "")) if m else None
    except Exception:
        return None


def money(v):
    v = num(v)
    return "" if v is None else f"{v:.2f}"


def write_rows(rows, out_csv):
    Path(out_csv).parent.mkdir(parents=True, exist_ok=True)
    headers = [
        "UPC",
        "Precio sin promoción",
        "Precio con promoción",
        "Nombre del producto",
        "Fecha Scrapping",
    ]
    new = not Path(out_csv).exists()
    with open(out_csv, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=headers)
        if new:
            w.writeheader()
        for r in rows:
            w.writerow(r)


def clean_digits(s):
    return re.sub(r"\D", "", str(s or ""))


def safe_text(r):
    try:
        return (r.text() or "")[:300].replace("\n", " ")
    except Exception:
        return "<sin cuerpo>"


# OCC API client for product search and details


class OCC:
    def __init__(self, context):
        self.req = context.request

    def search(self, q):
        url = f"{API_HOST}{PREFIX}/{SITE_ID}/products/search"
        params = {
            "query": q,
            "curr": CURR,
            "lang": LANG,
            "pageSize": "24",
            "currentPage": "0",
            "fields": "products(code,name)",
        }
        r = self.req.get(url, params=params, headers=COMMON_HEADERS, timeout=15000)
        if not r.ok:
            return []
        try:
            return r.json().get("products") or []
        except Exception:
            return []

    def detail(self, code):
        url = f"{API_HOST}{PREFIX}/{SITE_ID}/products/{code}"
        params = {"fields": "FULL", "curr": CURR, "lang": LANG}
        r = self.req.get(url, params=params, headers=COMMON_HEADERS, timeout=15000)
        if not r.ok:
            return {}
        try:
            return r.json()
        except Exception:
            return {}


def upc_matches(detail_json, upc):
    t = clean_digits(upc)
    if not t:
        return False
    for k in ("gtin", "ean", "upc", "sku"):
        if clean_digits(detail_json.get(k)) == t:
            return True
    for cl in detail_json.get("classifications", []) or []:
        for feat in cl.get("features", []) or []:
            for val in feat.get("featureValues", []) or []:
                if clean_digits(val.get("value")) == t:
                    return True
            if clean_digits(feat.get("value")) == t:
                return True
    s = json.dumps(detail_json, ensure_ascii=False)
    return any(m.group(1) == t for m in re.finditer(r"(\d{12,14})", s))


# Anonymous cart management


class Cart:
    def __init__(self, context):
        self.req = context.request

    def create(self):
        base = f"{API_HOST}{PREFIX}/{SITE_ID}/users/anonymous/carts"
        r = self.req.post(
            base,
            params={"lang": LANG, "curr": CURR},
            headers=COMMON_HEADERS,
            timeout=15000,
        )
        if not r.ok:
            return None
        try:
            j = r.json()
        except Exception:
            return None

        guid = j.get("guid")
        code = j.get("code")

        if not guid:
            r2 = self.req.get(
                base,
                params={"fields": "DEFAULT", "lang": LANG, "curr": CURR},
                headers=COMMON_HEADERS,
                timeout=15000,
            )
            if r2.ok:
                try:
                    arr = r2.json()
                    if isinstance(arr, list) and arr:
                        guid = arr[0].get("guid") or arr[0].get("code")
                except Exception:
                    pass
            if not guid:
                r3 = self.req.get(
                    f"{base}/current",
                    params={"fields": "DEFAULT", "lang": LANG, "curr": CURR},
                    headers=COMMON_HEADERS,
                    timeout=15000,
                )
                if r3.ok:
                    try:
                        cur = r3.json()
                        guid = cur.get("guid") or cur.get("code")
                    except Exception:
                        pass

        if guid:
            return guid
        if code:
            return code
        return None

    def add_entry(self, cart_id, code, qty=1):
        # Add product to cart using confirmed API format
        url = f"{API_HOST}{PREFIX}/{SITE_ID}/users/anonymous/carts/{cart_id}/entries"
        params = {"lang": LANG, "curr": CURR}
        headers = {**COMMON_HEADERS, "Content-Type": "application/json"}
        body = json.dumps({"product": {"code": code}, "quantity": qty})
        r = self.req.post(url, params=params, data=body, headers=headers, timeout=15000)
        if r.ok:
            return True
        return False

    def get_prices(self, cart_id, entry_idx=0):
        fields = (
            "entries(entryNumber,product(code,name),"
            "basePrice(value,formattedValue),totalPrice(value,formattedValue))"
        )
        url = f"{API_HOST}{PREFIX}/{SITE_ID}/users/anonymous/carts/{cart_id}"
        params = {"fields": fields, "lang": LANG, "curr": CURR}
        r = self.req.get(url, params=params, headers=COMMON_HEADERS, timeout=15000)
        if not r.ok:
            return None
        try:
            j = r.json()
            ents = j.get("entries") or []
            if not ents:
                return None
            e = ents[entry_idx]
            base = num((e.get("basePrice") or {}).get("value"))
            total = num((e.get("totalPrice") or {}).get("value"))
            name = ((e.get("product") or {}).get("name") or "").strip()
            return base, total, name
        except Exception:
            return None

    def remove(self, cart_id, entry_idx=0):
        url = (
            f"{API_HOST}{PREFIX}/{SITE_ID}/users/anonymous/carts/"
            f"{cart_id}/entries/{entry_idx}"
        )
        try:
            self.req.delete(url, headers=COMMON_HEADERS, timeout=10000)
        except Exception:
            pass


# Load UPC codes from JSON file


def load_upcs(path):
    p = Path(path)
    if not p.exists():
        print(f" No existe {path}. Crea un JSON lista de UPCs.")
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Handle both old format (array) and new format (object with upcs key)
    if isinstance(data, list):
        return [str(x) for x in data]
    elif isinstance(data, dict) and "upcs" in data:
        return [str(x) for x in data["upcs"]]
    else:
        print("upc_list.json debe ser lista JSON o objeto con clave 'upcs'.")
        sys.exit(1)


# Main scraping function


def main(upc_path="upc_list.json", out_csv="salida_san_pablo.csv", headed=False):
    upcs = load_upcs(upc_path)
    rows = []

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir="user_data_cart",
            headless=not headed,
            viewport={"width": 1280, "height": 800},
            locale="es-MX",
            timezone_id="America/Mexico_City",
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-extensions",
                "--disable-gpu",
            ],
        )
        occ = OCC(context)
        cart = Cart(context)

        cart_id = cart.create()
        if not cart_id:
            print("Error: No se pudo crear carrito.")
            sys.exit(1)

        for i, upc in enumerate(upcs, 1):
            print(f"[{i}/{len(upcs)}] UPC {upc} …")
            try:
                # Search for product candidates
                prods = occ.search(upc) or occ.search(f":relevance:freeText:{upc}")
                if not prods:
                    rows.append(
                        {
                            "UPC": upc,
                            "Precio sin promoción": "",
                            "Precio con promoción": "",
                            "Nombre del producto": "",
                            "Fecha Scrapping": now_str(),
                        }
                    )
                    continue

                # Find the product that matches the UPC
                picked = None
                detail = {}
                for pdt in prods:
                    code = pdt.get("code")
                    if not code:
                        continue
                    dj = occ.detail(code)
                    if dj and upc_matches(dj, upc):
                        picked, detail = pdt, dj
                        break
                if not picked:
                    picked = prods[0]
                    detail = (
                        occ.detail(picked.get("code")) if picked.get("code") else {}
                    )

                code = picked.get("code")
                name = (detail.get("name") or picked.get("name") or "").strip()

                # Add to cart and get prices
                if not cart.add_entry(cart_id, code, qty=1):
                    rows.append(
                        {
                            "UPC": upc,
                            "Precio sin promoción": "",
                            "Precio con promoción": "",
                            "Nombre del producto": name,
                            "Fecha Scrapping": now_str(),
                        }
                    )
                    continue

                # Small delay for promotion engine
                sleep(0.2)
                got = cart.get_prices(cart_id, entry_idx=0)
                if not got:
                    # Quick retry
                    sleep(0.4)
                    got = cart.get_prices(cart_id, entry_idx=0)

                if not got:
                    rows.append(
                        {
                            "UPC": upc,
                            "Precio sin promoción": "",
                            "Precio con promoción": "",
                            "Nombre del producto": name,
                            "Fecha Scrapping": now_str(),
                        }
                    )
                    cart.remove(cart_id, entry_idx=0)
                    continue

                base, total, name2 = got
                if name2:
                    name = name2

                promo = (
                    total
                    if (total is not None and base is not None and total < base - 1e-9)
                    else None
                )

                rows.append(
                    {
                        "UPC": upc,
                        "Precio sin promoción": money(base),
                        "Precio con promoción": money(promo),
                        "Nombre del producto": name,
                        "Fecha Scrapping": now_str(),
                    }
                )

                # Clean cart entry for reuse
                cart.remove(cart_id, entry_idx=0)

            except Exception:
                rows.append(
                    {
                        "UPC": upc,
                        "Precio sin promoción": "",
                        "Precio con promoción": "",
                        "Nombre del producto": "",
                        "Fecha Scrapping": now_str(),
                    }
                )

        context.close()

    write_rows(rows, out_csv)
    print(f"Proceso completado: {len(upcs)} UPCs procesados")
    print(f"Resultados guardados en: {out_csv}")


if __name__ == "__main__":
    upc_path = "upc_list.json"
    out_csv = "salida.csv"
    headed = False
    for a in sys.argv[1:]:
        if a == "--headed":
            headed = True
        elif a.startswith("--upcs="):
            upc_path = a.split("=", 1)[1]
        elif a.startswith("--out="):
            out_csv = a.split("=", 1)[1]
    main(upc_path=upc_path, out_csv=out_csv, headed=headed)
