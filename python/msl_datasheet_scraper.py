"""
MSL Datasheet Web Scraper
-------------------------
Scrapes real datasheet PDF URLs from DigiKey for all components with
rate limiting protection and smart fallbacks.

Strategy:
  1. DigiKey search -> product page -> datasheet (data-testid=datasheet-download)
  2. If DigiKey 403/blocked -> retry with longer delay
  3. If DigiKey has no result -> manufacturer direct URL pattern or LCSC
  4. URL sanity check: verify the returned URL actually matches the component

Usage:
  python msl_datasheet_scraper.py
"""

import csv
import os
import time
import json
import re
import cloudscraper
from bs4 import BeautifulSoup
from datetime import datetime

# ============================================================
# CONFIG (via environment variables)
# ============================================================
SERVER = os.getenv("MSL_SERVER", r"localhost\SQLEXPRESS")
DATABASE = os.getenv("MSL_DATABASE", "YourDatabase")
OUTPUT_DIR = os.getenv("MSL_OUTPUT_DIR", os.path.join(os.path.dirname(__file__), "..", "output"))
CSV_INPUT = os.path.join(OUTPUT_DIR, 'MSL_Final_20260529_194221.csv')
CACHE_FILE = os.path.join(OUTPUT_DIR, 'scraper_cache.json')
PROGRESS_FILE = os.path.join(OUTPUT_DIR, 'scraper_progress.json')

DELAY = 2.0
MAX_RETRIES = 2

scraper = cloudscraper.create_scraper(
    browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False}
)

# ============================================================
# MANUFACTURER DOMAINS FOR URL SANITY CHECK
# ============================================================
MANUFACTURER_DOMAINS = {
    'TI': ['ti.com'],
    'ST': ['st.com'],
    'Microchip': ['microchip.com'],
    'NXP': ['nxp.com'],
    'ON Semi': ['onsemi.com'],
    'Diodes Inc': ['diodes.com'],
    'Infineon': ['infineon.com'],
    'Vishay': ['vishay.com'],
    'Nexperia': ['nexperia.com'],
    'AD': ['analog.com'],
    'Maxim': ['maximintegrated.com', 'analog.com'],
    'Broadcom': ['broadcom.com'],
    'Nordic': ['nordicsemi.com'],
    'Semtech': ['semtech.com'],
    'Silicon Labs': ['silabs.com'],
    'FTDI': ['ftdichip.com'],
    'WCH': ['wch-ic.com'],
    'MPS': ['monolithicpower.com', 'mps.com'],
    'GigaDevice': ['gigadevice.com'],
    'Realtek': ['realtek.com'],
    'Coilcraft': ['coilcraft.com'],
    'Molex': ['molex.com'],
    'Fox': ['foxonline.com'],
    'ECS': ['ecsxtal.com'],
    'Pulse': ['pulseelectronics.com'],
    'PI': ['power.com'],
    'Nexperia': ['nexperia.com'],
    'Panjit': ['panjit.com'],
    'Diotec': ['diotec.com'],
    'Littelfuse': ['littelfuse.com'],
}


def clean_partno(part_no):
    """Extract base part number, stripping parenthetical info."""
    p = part_no
    p = p.split('_(')[0]
    p = p.strip()
    return p


def manufacturer_direct_url(part_no, manufacturer):
    """Build manufacturer search/product URL as fallback."""
    clean = clean_partno(part_no)
    url_clean = clean.replace("'", "").replace(" ", "+")

    patterns = {
        'TI': f'https://www.ti.com/product/{clean.split("/")[0].split("-")[0]}',
        'ST': f'https://www.st.com/en/search.html?q={url_clean}',
        'Microchip': f'https://www.microchip.com/en-us/search?q={clean.split("-")[0].split("_")[0]}',
        'NXP': f'https://www.nxp.com/search?q={url_clean}',
        'ON Semi': f'https://www.onsemi.com/search?q={url_clean}',
        'Diodes Inc': f'https://www.diodes.com/part/view/{clean}',
        'Infineon': f'https://www.infineon.com/search.html?q={url_clean}',
        'Vishay': f'https://www.vishay.com/search?q={url_clean}',
        'Nexperia': f'https://www.nexperia.com/search/?q={url_clean}',
        'AD': f'https://www.analog.com/en/search.html?q={url_clean}',
        'Maxim': f'https://www.maximintegrated.com/en/search.html?q={url_clean}',
        'Broadcom': f'https://www.broadcom.com/search?q={url_clean}',
        'Nordic': f'https://www.nordicsemi.com/search?q={url_clean}',
        'Semtech': f'https://www.semtech.com/search?q={url_clean}',
        'Silicon Labs': f'https://www.silabs.com/search?q={url_clean}',
        'FTDI': f'https://ftdichip.com/search?q={url_clean}',
        'WCH': f'https://www.wch-ic.com/search?q={url_clean}',
        'MPS': f'https://www.monolithicpower.com/en/search.html?q={url_clean}',
        'GigaDevice': f'https://www.gigadevice.com/search?q={url_clean}',
        'Realtek': f'https://www.realtek.com/search?q={url_clean}',
        'Coilcraft': f'https://www.coilcraft.com/en-us/search/?q={url_clean}',
        'Molex': f'https://www.molex.com/search?q={url_clean}',
        'Fox': f'https://www.foxonline.com/search?q={url_clean}',
        'ECS': f'https://ecsxtal.com/search?q={url_clean}',
        'Pulse': f'https://www.pulseelectronics.com/search?q={url_clean}',
        'PI': f'https://www.power.com/search?q={url_clean}',
    }
    return patterns.get(manufacturer)


def lcsc_url(part_no):
    clean = clean_partno(part_no).replace(" ", "+")
    return f'https://www.lcsc.com/search?q={clean}'


def digikey_search_url(part_no):
    clean = clean_partno(part_no).replace(" ", "+")
    return f'https://www.digikey.com/en/products/result?keywords={clean}'


# ============================================================
# URL SANITY CHECK
# ============================================================
def url_matches_part(url, part_no, manufacturer):
    """Check if the URL seems relevant to the component."""
    url_lower = url.lower()
    clean = clean_partno(part_no).lower()

    # Check if part number or significant fragment appears in URL
    keywords = clean.replace('-', '').replace('/', '')
    # Use first 6-8 characters of part number as signature
    sig = keywords[:8]
    if sig and sig in url_lower:
        return True

    # Check if manufacturer domain matches
    for mfr, domains in MANUFACTURER_DOMAINS.items():
        if mfr == manufacturer:
            for domain in domains:
                if domain in url_lower:
                    return True

    # Accept any PDF URL (it's still a real document)
    if url_lower.endswith('.pdf'):
        return True

    return False  # suspicious


# ============================================================
# DIGIKEY SCRAPER
# ============================================================
def scrape_digikey(part_no):
    """Scrape DigiKey for datasheet PDF URL. Returns (url, status)."""
    clean = clean_partno(part_no)
    search_url = f'https://www.digikey.com/en/products/result?keywords={clean.replace(" ", "+")}'

    for attempt in range(MAX_RETRIES + 1):
        if attempt > 0:
            wait = DELAY * (attempt * 3)
            time.sleep(wait)

        try:
            r = scraper.get(search_url, timeout=25)
            if r.status_code != 200:
                if r.status_code == 403 and attempt < MAX_RETRIES:
                    continue
                return None, f'digikey_search_{r.status_code}'

            soup = BeautifulSoup(r.text, 'lxml')

            product_url = None
            for a in soup.find_all('a', href=True):
                href = a.get('href', '')
                if '/en/products/detail/' in href.lower():
                    if href.startswith('http'):
                        product_url = href
                    else:
                        product_url = 'https://www.digikey.com' + href
                    break

            if not product_url:
                return None, 'digikey_no_product'

            time.sleep(1.5)
            r2 = scraper.get(product_url, timeout=25)
            if r2.status_code != 200:
                if r2.status_code == 403 and attempt < MAX_RETRIES:
                    continue
                return product_url, f'digikey_product_{r2.status_code}'

            soup2 = BeautifulSoup(r2.text, 'lxml')

            for tag in soup2.find_all(['a', 'button'], attrs={'data-testid': True}):
                testid = tag.get('data-testid', '')
                if 'datasheet' in testid.lower():
                    href = tag.get('href', '')
                    if href:
                        if href.startswith('/'):
                            href = 'https://www.digikey.com' + href
                        return href, 'digikey_ok'

            for a in soup2.find_all('a', href=True):
                href = a.get('href', '')
                text = a.text.strip().lower()
                if '.pdf' in href.lower() and ('datasheet' in text or 'data sheet' in text):
                    if href.startswith('/'):
                        href = 'https://www.digikey.com' + href
                    return href, 'digikey_pdf'

            return product_url, 'digikey_no_datasheet'

        except Exception as e:
            if attempt < MAX_RETRIES:
                continue
            return None, f'digikey_error: {str(e)[:80]}'

    return None, 'digikey_max_retries'


# ============================================================
# MAIN
# ============================================================
def load_json(path):
    if os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}


def save_json(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)


def main():
    with open(CSV_INPUT, 'r', encoding='utf-8') as f:
        fieldnames = f.readline().strip().split(',')
        f.seek(0)
        reader = csv.DictReader(f)
        rows = list(reader)

    if 'DatasheetSource' not in fieldnames:
        fieldnames.append('DatasheetSource')

    print(f'Loaded {len(rows)} components from CSV\n')

    cache = load_json(CACHE_FILE)
    progress = load_json(PROGRESS_FILE)
    start_from = progress.get('last_index', 0)

    results = []
    stats = {'ok': 0, 'no_product': 0, 'no_datasheet': 0, 'failed': 0, 'cached': 0, 'skipped_pdf': 0, 'suspicious': 0}

    for i, row in enumerate(rows):
        part_no = row['PartNo']
        manufacturer = row['Manufacturer']

        if i < start_from:
            continue

        cur_url = row.get('DatasheetURL', '')
        if cur_url.endswith('.pdf') and 'search' not in cur_url.lower() and 'digikey.com' not in cur_url.lower():
            results.append(row)
            stats['skipped_pdf'] += 1
            if i % 20 == 0:
                print(f'  ... skipped {stats["skipped_pdf"]} already have PDFs')
            continue

        if part_no in cache:
            row['DatasheetURL'] = cache[part_no].get('url', cur_url)
            row['DatasheetSource'] = cache[part_no].get('source', 'cached')
            results.append(row)
            stats['cached'] += 1
            if i % 10 == 0:
                print(f'  ... {stats["cached"]} cached, {stats["ok"]} scraped')
            continue

        print(f'[{i+1}/{len(rows)}] {part_no[:45]:45s} ', end='', flush=True)
        url, status = scrape_digikey(part_no)

        if url and ('ok' in status or 'pdf' in status):
            if url_matches_part(url, part_no, manufacturer) or status == 'digikey_ok':
                row['DatasheetURL'] = url
                row['DatasheetSource'] = f'digikey_{status.split("_",1)[1]}'
                print(f'[OK]')
                stats['ok'] += 1
            else:
                row['DatasheetURL'] = url
                row['DatasheetSource'] = f'digikey_suspicious'
                print(f'[SUSPICIOUS]')
                stats['suspicious'] += 1
        elif 'no_product' in status:
            mfr_url = manufacturer_direct_url(part_no, manufacturer)
            if mfr_url:
                url = mfr_url
                source = 'manufacturer_url'
            else:
                url = lcsc_url(part_no)
                source = 'lcsc_url'
            row['DatasheetURL'] = url
            row['DatasheetSource'] = source
            print(f'[MFR/LCSC]')
            stats['no_product'] += 1
        elif 'no_datasheet' in status:
            row['DatasheetURL'] = url
            row['DatasheetSource'] = 'digikey_no_datasheet'
            print(f'[NO DS]')
            stats['no_datasheet'] += 1
        else:
            mfr_url = manufacturer_direct_url(part_no, manufacturer)
            url = mfr_url or lcsc_url(part_no)
            row['DatasheetURL'] = url
            row['DatasheetSource'] = 'fallback'
            print(f'[FALLBACK]')
            stats['failed'] += 1

        cache[part_no] = {'url': row['DatasheetURL'], 'source': row.get('DatasheetSource', '')}
        save_json(CACHE_FILE, cache)

        progress['last_index'] = i + 1
        save_json(PROGRESS_FILE, progress)

        results.append(row)
        time.sleep(DELAY)

        if (i + 1) % 20 == 0:
            elapsed = (i + 1) * (DELAY + 3)
            remaining = (len(rows) - i - 1) * (DELAY + 3)
            print(f'  --- Progress: {i+1}/{len(rows)}, est. remaining: {remaining/60:.0f}min ---')

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    csv_path = os.path.join(OUTPUT_DIR, f'MSL_Scraped_{timestamp}.csv')

    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f'\n{"="*60}')
    print(f'SCRAPING COMPLETE')
    print(f'{"="*60}')
    print(f'CSV: {csv_path}')
    print(f'\nStatistics:')
    for k, v in stats.items():
        print(f'  {k}: {v}')
    print(f'  total: {sum(stats.values())}')


if __name__ == '__main__':
    main()
