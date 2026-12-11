#!/usr/bin/env python3
"""Met à jour data/veilles-flux.json à partir de flux RSS/Atom.

Lancé chaque jour par la GitHub Action .github/workflows/veille.yml.
Uniquement la bibliothèque standard de Python : rien à installer.
"""
import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "veilles-flux.json"
MAX_ITEMS = 6           # articles affichés par veille
MAX_AGE_DAYS = 180      # on ignore les articles plus vieux


def gnews(query):
    """Flux Google Actualités (France, en français) pour une recherche."""
    q = urllib.parse.quote(query)
    return f"https://news.google.com/rss/search?q={q}&hl=fr&gl=FR&ceid=FR:fr"


# Pour chaque veille : les flux à lire et, pour les flux généralistes,
# les mots-clés qui doivent apparaître dans le titre ou le résumé.
VEILLES = {
    "tech-perimetre": {
        "feeds": [
            ("CERT-FR", "https://cert.cyber.gouv.fr/alerte/feed/", None),
            ("CERT-FR", "https://www.cert.ssi.gouv.fr/alerte/feed/", None),
            ("CERT-FR", "https://cert.cyber.gouv.fr/avis/feed/", "PERIMETRE"),
            ("CERT-FR", "https://www.cert.ssi.gouv.fr/avis/feed/", "PERIMETRE"),
            ("CERT Santé", "https://cyberveille.esante.gouv.fr/alertes-et-vulnerabilites/rss.xml", "PERIMETRE"),
            ("Actualités", gnews('vulnérabilité exploitée (pare-feu OR VPN OR firewall) CERT-FR'), None),
        ],
    },
    "tech-zerotrust": {
        "feeds": [
            ("IT-Connect", "https://www.it-connect.fr/feed/", "ZEROTRUST"),
            ("Actualités", gnews('"zero trust" OR ZTNA OR "segmentation réseau" entreprise'), None),
        ],
    },
    "jur-rgpd": {
        "feeds": [
            ("CNIL", "https://www.cnil.fr/fr/rss.xml", None),
            ("Actualités", gnews('CNIL sanction sécurité des données OR "données de santé" RGPD'), None),
        ],
    },
    "jur-nis2": {
        "feeds": [
            ("ANSSI", "https://cyber.gouv.fr/actualites/rss.xml", "NIS2"),
            ("Actualités", gnews('NIS2 OR "NIS 2" France "loi résilience" OR transposition OR ANSSI'), None),
        ],
    },
}

KEYWORDS = {
    "PERIMETRE": ["pare-feu", "firewall", "vpn", "fortinet", "fortigate", "cisco", "pfsense", "netgate",
                  "sonicwall", "ivanti", "stormshield", "palo alto", "check point", "citrix", "openvpn",
                  "snort", "windows server", "active directory", "zabbix", "proxmox", "glpi", "ubiquiti",
                  "unifi", "exchange", "routeur", "commutateur", "switch"],
    "ZEROTRUST": ["zero trust", "ztna", "segmentation", "vlan", "mfa", "moindre privilège",
                  "microsegmentation", "sase"],
    "NIS2": ["nis 2", "nis2", "résilience", "directive", "monespacenis2"],
}

# Articles sans intérêt pour la veille (agenda, rediffusions…)
EXCLUDE = ["ordre du jour", "rediffusion", "webinaire", "journée rgpd", "séance plénière", "recrute", "guide complet de conformité pour 2025"]

UA = "Mozilla/5.0 (veille portfolio BTS SIO; +https://github.com/)"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read()


def clean(text, limit=220):
    text = unescape(re.sub(r"<[^>]+>", " ", text or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "…"


def parse_date(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc)


def local(tag):
    return tag.rsplit("}", 1)[-1]


def parse_feed(data, default_source):
    root = ET.fromstring(data)
    items = []
    for el in root.iter():
        if local(el.tag) not in ("item", "entry"):
            continue
        f = {local(c.tag): c for c in el}
        title = clean(f["title"].text if "title" in f else "", 200)
        link = ""
        if "link" in f:
            link = (f["link"].text or "").strip() or f["link"].get("href", "")
        date = None
        for k in ("pubDate", "published", "updated", "date"):
            if k in f and f[k].text:
                date = parse_date(f[k].text)
                if date:
                    break
        summary = ""
        for k in ("description", "summary", "content"):
            if k in f and f[k].text:
                summary = clean(f[k].text)
                break
        source = default_source
        if "source" in f and (f["source"].text or "").strip():
            source = f["source"].text.strip()
            if source.lower().startswith("rss"):
                source = default_source
            # Google Actualités ajoute « - Source » à la fin du titre
            title = re.sub(r"\s+-\s+" + re.escape(source) + r"$", "", title)
        if summary and title and summary.startswith(title[:40]):
            summary = ""
        if title and link:
            items.append({"title": title, "link": link, "date": date, "source": source, "summary": summary})
    return items


def main():
    previous = {}
    if OUT.exists():
        try:
            previous = json.loads(OUT.read_text(encoding="utf-8")).get("veilles", {})
        except ValueError:
            previous = {}

    limit_date = datetime.now(timezone.utc) - timedelta(days=MAX_AGE_DAYS)
    result, errors = {}, []
    for key, conf in VEILLES.items():
        found = []
        for source, url, kw in conf["feeds"]:
            try:
                items = parse_feed(fetch(url), source)
            except Exception as e:  # un flux en panne ne bloque pas les autres
                errors.append(f"{key}: {url} -> {e.__class__.__name__}: {e}")
                continue
            if kw:
                words = KEYWORDS[kw]
                items = [i for i in items if any(w in (i["title"] + " " + i["summary"]).lower() for w in words)]
            items = [i for i in items if not any(x in i["title"].lower() for x in EXCLUDE)]
            found.extend(items)

        seen, uniq = set(), []
        for it in sorted(found, key=lambda i: i["date"] or limit_date, reverse=True):
            norm = re.sub(r"\W+", "", it["title"].lower())[:70]
            if norm in seen or (it["date"] and it["date"] < limit_date):
                continue
            seen.add(norm)
            uniq.append({**it, "date": it["date"].strftime("%Y-%m-%d") if it["date"] else ""})
            if len(uniq) >= MAX_ITEMS:
                break

        if uniq:
            result[key] = uniq
        else:  # aucun flux n'a répondu : on garde les articles de la veille précédente
            result[key] = previous.get(key, [])
            errors.append(f"{key}: aucun article récupéré, anciens articles conservés")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    payload = {"updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "veilles": result}
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    for e in errors:
        print("ATTENTION", e, file=sys.stderr)
    print({k: len(v) for k, v in result.items()})


if __name__ == "__main__":
    main()
