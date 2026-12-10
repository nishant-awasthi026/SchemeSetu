"""Scrape raw scheme data from trusted government websites.

Usage (anywhere in the backend):

    from Services.Scraping import scrapedData
    rawData = scrapedData()            # list of {"text", "metadata"} documents

Scrapy runs on Twisted, whose reactor can only be started once per process. To keep
the FastAPI server (and the daily scheduler) able to scrape again and again, the spider
runs in a child process (Services/Scraping/spider.py) that writes JSON lines to
Backend/DB/raw/, which are read back here.
"""
import hashlib
import json
import logging
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Iterable, Optional

from config import settings
from schemas.constants import ALL_INDIA

log = logging.getLogger("schemesetu.scraping")

# list trusted govt sites — grouped by the state whose schemes they publish
TRUSTED_SITES: dict[str, list[str]] = {
    # ---------- Central government ----------
    ALL_INDIA: [
        "https://www.myscheme.gov.in",
        "https://pib.gov.in",
        "https://egazette.gov.in",
        "https://www.india.gov.in",
        "https://www.mygov.in",
        "https://web.umang.gov.in",
        "https://dbtbharat.gov.in",
        "https://www.jansamarth.in",
        "https://scholarships.gov.in",
        "https://pmkisan.gov.in",
        "https://beneficiary.nha.gov.in",
        "https://pmay-urban.gov.in",
        "https://pmayg.dord.gov.in",
    ],
    # ---------- States ----------
    "Andhra Pradesh": ["https://www.ap.gov.in", "https://apseva.ap.gov.in"],
    "Arunachal Pradesh": ["https://arunachalpradesh.gov.in", "https://eservice.arunachal.gov.in"],
    "Assam": ["https://assam.gov.in", "https://sewasetu.assam.gov.in"],
    "Bihar": [
        "https://state.bihar.gov.in",
        "https://serviceonline.bihar.gov.in",
        # DRCC portal: Student Credit Card, Swayam Sahayata Bhatta, Kushal Yuva. It is its own
        # site, so the spider never reaches it from state.bihar.gov.in (it stays on one site).
        "https://www.7nishchay-yuvaupmission.bihar.gov.in",
    ],
    "Chhattisgarh": ["https://cgstate.gov.in", "https://edistrict.cgstate.gov.in"],
    "Goa": ["https://www.goa.gov.in", "https://goaonline.gov.in"],
    "Gujarat": [
        "https://gujaratindia.gov.in",
        "https://www.digitalgujarat.gov.in",
        "https://esamajkalyan.gujarat.gov.in",
    ],
    "Haryana": ["https://haryana.gov.in", "https://saralharyana.gov.in"],
    "Himachal Pradesh": ["https://himachal.nic.in", "https://edistrict.hp.gov.in"],
    "Jharkhand": ["https://www.jharkhand.gov.in", "https://jharsewa.jharkhand.gov.in"],
    "Karnataka": ["https://karnataka.gov.in", "https://sevasindhu.karnataka.gov.in"],
    "Kerala": ["https://kerala.gov.in", "https://edistrict.kerala.gov.in"],
    "Madhya Pradesh": ["https://mp.gov.in", "https://mpedistrict.gov.in", "https://samagra.gov.in"],
    "Maharashtra": [
        "https://maharashtra.gov.in",
        "https://aaplesarkar.mahaonline.gov.in",
        "https://mahadbt.maharashtra.gov.in",
    ],
    "Manipur": ["https://manipur.gov.in"],
    "Meghalaya": ["https://meghalaya.gov.in", "https://meghalayaonline.gov.in"],
    "Mizoram": ["https://mizoram.gov.in"],
    "Nagaland": ["https://www.nagaland.gov.in"],
    "Odisha": ["https://odisha.gov.in", "https://odishaone.gov.in"],
    "Punjab": ["https://punjab.gov.in", "https://connect.punjab.gov.in"],
    "Rajasthan": [
        "https://rajasthan.gov.in",
        "https://jansoochna.rajasthan.gov.in",
        "https://sso.rajasthan.gov.in",
        "https://dipr.rajasthan.gov.in",
    ],
    "Sikkim": ["https://www.sikkim.gov.in"],
    "Tamil Nadu": ["https://www.tn.gov.in", "https://www.tnesevai.tn.gov.in"],
    "Telangana": ["https://www.telangana.gov.in", "https://ts.meeseva.telangana.gov.in"],
    "Tripura": ["https://tripura.gov.in"],
    "Uttar Pradesh": ["https://up.gov.in", "https://edistrict.up.gov.in"],
    "Uttarakhand": ["https://uk.gov.in", "https://eservices.uk.gov.in"],
    "West Bengal": ["https://wb.gov.in", "https://wb.gov.in/government-schemes.aspx"],
    # ---------- Union Territories ----------
    "Andaman and Nicobar Islands": [
        "https://andamannicobar.gov.in",
        "https://anieseva.andamannicobar.gov.in",
    ],
    "Chandigarh": ["https://chandigarh.gov.in"],
    "Dadra and Nagar Haveli and Daman and Diu": ["https://ddd.gov.in"],
    "Delhi": ["https://delhi.gov.in", "https://edistrict.delhigovt.nic.in"],
    "Jammu and Kashmir": ["https://jk.gov.in", "https://eunnat.jk.gov.in"],
    "Ladakh": ["https://ladakh.gov.in"],
    "Lakshadweep": ["https://lakshadweep.gov.in"],
    "Puducherry": ["https://www.py.gov.in"],
}

# flat list, kept for anything that just needs every trusted URL
TrustedSites: list[str] = [url for urls in TRUSTED_SITES.values() for url in urls]


def source_id_for(url: str) -> str:
    """Stable id for a scraped page — used to replace its old chunks on the next update."""
    return "web:" + hashlib.sha1(url.encode("utf-8")).hexdigest()[:20]


def _selected_sites(states: Optional[Iterable[str]]) -> list[dict]:
    wanted = {s.lower() for s in states} if states else None
    sites = []
    for state, urls in TRUSTED_SITES.items():
        if wanted and state.lower() not in wanted:
            continue
        sites.extend({"url": url, "state": state} for url in urls)
    return sites


def scrapedData(
    states: Optional[Iterable[str]] = None,
    max_pages_per_site: Optional[int] = None,
    depth: Optional[int] = None,
    timeout: Optional[int] = None,
) -> list[dict]:
    """Crawl the trusted sites with Scrapy and return clean text documents.

    Each document looks like:
        {"text": "...", "metadata": {"source_id", "url", "title", "state", "kind": "web", "scraped_at"}}

    states: optional subset of TRUSTED_SITES keys (e.g. ["All India", "Bihar"]).
    """
    sites = _selected_sites(states)
    if not sites:
        log.warning("No trusted sites selected for states=%s", states)
        return []

    settings.RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    sites_file = settings.RAW_DATA_DIR / f"sites-{stamp}.json"
    out_file = settings.RAW_DATA_DIR / f"scraped-{stamp}.jsonl"
    sites_file.write_text(json.dumps(sites), encoding="utf-8")

    cmd = [
        sys.executable,
        "-m",
        "Services.Scraping.spider",
        "--sites",
        str(sites_file),
        "--out",
        str(out_file),
        "--max-pages",
        str(max_pages_per_site or settings.SCRAPE_MAX_PAGES_PER_SITE),
        "--depth",
        str(depth if depth is not None else settings.SCRAPE_DEPTH),
    ]
    budget = timeout or settings.SCRAPE_TIMEOUT_SECONDS
    cmd += ["--timeout", str(budget)]
    log.info("Scraping %d trusted sites (timeout %ss)...", len(sites), budget)
    try:
        # the spider also enforces CLOSESPIDER_TIMEOUT a little below this budget
        subprocess.run(cmd, cwd=settings.BASE_DIR, timeout=budget + 60, check=False)
    except subprocess.TimeoutExpired:
        log.error("Scraper exceeded %ss and was stopped; keeping pages collected so far", budget)
    finally:
        sites_file.unlink(missing_ok=True)

    documents = _read_scraped(out_file)
    log.info("Scraped %d usable pages -> %s", len(documents), out_file.name)
    _prune_old_raw_files(keep=3)
    return documents


def _read_scraped(path: Path) -> list[dict]:
    if not path.exists():
        return []
    seen: set[str] = set()
    documents: list[dict] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            url, text = item.get("url"), (item.get("text") or "").strip()
            if not url or not text or url in seen:
                continue
            seen.add(url)
            documents.append(
                {
                    "text": text,
                    "metadata": {
                        "source_id": source_id_for(url),
                        "url": url,
                        "title": item.get("title") or url,
                        "state": item.get("state") or ALL_INDIA,
                        "kind": "web",
                        "scraped_at": item.get("scraped_at"),
                    },
                }
            )
    return documents


def _prune_old_raw_files(keep: int) -> None:
    files = sorted(settings.RAW_DATA_DIR.glob("scraped-*.jsonl"))
    for old in files[:-keep]:
        old.unlink(missing_ok=True)
