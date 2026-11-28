import os
import re
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

URL = "https://catalog.onliner.by/sdapi/catalog.api/search/dram"
PARAMS = {
    "dramkit[0]": "ddr4dimm",
    "dramkit[1]": "ddr4sodimm",
    "dramkit[operation]": "union",
}
HEADERS = {"User-Agent": "Mozilla/5.0"}
OUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "result.txt")

# Сессия, которая сама повторяет запрос при временных сбоях сервера
session = requests.Session()
retry = Retry(total=3, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
session.mount("https://", HTTPAdapter(max_retries=retry))


def get_products():
    products, page = [], 1
    while True:
        try:
            r = session.get(
                URL,
                params={**PARAMS, "page": page},
                headers=HEADERS,
                timeout=(5, 15),  # 5 с на соединение, 15 с на ответ
            )
            r.raise_for_status()
            data = r.json()
        except (requests.exceptions.RequestException, ValueError) as e:
            print(f"Ошибка на странице {page}: {e}")
            break

        products += data["products"]
        print(f"Страница {page} из {data['page']['last']} загружена")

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
    products = get_products()
    if not products:
        print("Не удалось загрузить ни одного товара, файл не записан.")
        return

    result = []
    for p in products:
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

    with open(OUT_FILE, "w", encoding="utf-8") as f:
        f.write(f"Найдено модулей: {len(result)}\n\n")
        for i, x in enumerate(result, 1):
            f.write(f"{i}. {x['name']}\n")
            f.write(f"   {x['price']:.2f} Br за {x['gb']} ГБ = {x['per_gb']:.2f} Br/ГБ\n")
            f.write(f"   {x['url']}\n")

    print(f"Готово. Модулей: {len(result)}. Результат в файле: {OUT_FILE}")


main()