import re
import requests

URL = "https://catalog.onliner.by/sdapi/catalog.api/search/dram"
PARAMS = {
    "dramkit[0]": "ddr4dimm",
    "dramkit[1]": "ddr4sodimm",
    "dramkit[operation]": "union",
}
HEADERS = {"User-Agent": "Mozilla/5.0"}


def get_products():
    products, page = [], 1
    while True:
        r = requests.get(URL, params={**PARAMS, "page": page}, headers=HEADERS)
        data = r.json()
        products += data["products"]
        if page >= data["page"]["last"]:
            break
        page += 1
    return products


def get_capacity_gb(name):
    # "2x8GB" -> 16, "16GB" -> 16
    m = re.search(r"(\d+)\s*[xх]\s*(\d+)\s*GB", name, re.I)
    if m:
        return int(m.group(1)) * int(m.group(2))
    m = re.search(r"(\d+)\s*GB", name, re.I)
    return int(m.group(1)) if m else None


def main():
    result = []
    for p in get_products():
        price_info = (p.get("prices") or {}).get("price_min")
        if not price_info:
            continue
        price = float(price_info["amount"])
        gb = get_capacity_gb(p["full_name"])
        if not gb:
            continue

        result.append({
            "name": p["full_name"],
            "price": price,
            "gb": gb,
            "per_gb": price / gb,
            "url": p["html_url"],
        })

    result.sort(key=lambda x: x["per_gb"])

    for i, x in enumerate(result[:10], 1):
        print(f"{i}. {x['name']}")
        print(f"   {x['price']:.2f} Br за {x['gb']} ГБ = {x['per_gb']:.2f} Br/ГБ")
        print(f"   {x['url']}")


main()