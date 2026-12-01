import json
import re
import html
from datetime import datetime
import feedparser

# Tes flux RSS par source
FEEDS = [
    {"name": "CERT-FR", "url": "https://www.cert.ssi.gouv.fr/feed/", "default_cat": "Cybersécurité"},
    {"name": "ANSSI", "url": "https://cyber.gouv.fr/actualites/feed", "default_cat": "Cybersécurité"},
    {"name": "The Hacker News", "url": "https://feeds.feedburner.com/TheHackersNews", "default_cat": "Cybersécurité"},
    {"name": "IT-Connect", "url": "https://www.it-connect.fr/feed/", "default_cat": "Infrastructure & Cloud"},
    {"name": "BleepingComputer", "url": "https://www.bleepingcomputer.com/feed/", "default_cat": "Cybersécurité"},
    {"name": "CNIL", "url": "https://www.cnil.fr/fr/rss.xml", "default_cat": "Réglementation"},
]

# Mots-clés pour classer automatiquement dans tes 4 axes
KEYWORDS = {
    "Cybersécurité": ["cve", "faille", "vulnérabilité", "vulnerability", "ransomware", "malware", "exploit", "active directory", "kerberos", "wazuh", "suricata", "attaque", "phishing", "zero-day", "cert", "anssi"],
    "Infrastructure & Cloud": ["proxmox", "docker", "kubernetes", "k8s", "terraform", "ansible", "vmware", "virtualisation", "azure", "aws", "cloud", "linux", "debian", "windows server", "conteneur", "glpi", "zabbix"],
    "Réseau & Protocoles": ["bgp", "ospf", "wi-fi", "wifi", "sd-wan", "ipv6", "vlan", "switch", "routeur", "cisco", "ccna", "pfsense", "opnsense", "firewall", "pare-feu", "vpn", "dns", "tls"],
    "Réglementation": ["nis2", "rgpd", "gdpr", "cnil", "iso 27001", "iso 27005", "conformité", "réglementation", "directive", "dora", "ai act", "sanction"]
}

MAX_ARTICLES = 24  # Nombre maximum d'articles conservés dans veille.json


def clean_html(raw_html: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw_html or "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return (text[:210] + "...") if len(text) > 210 else text


def detect_category(title: str, summary: str, default_cat: str) -> str:
    content = f"{title} {summary}".lower()
    scores = {cat: 0 for cat in KEYWORDS}
    for cat, words in KEYWORDS.items():
        for w in words:
            if w in content:
                scores[cat] += 1
    best_cat = max(scores, key=scores.get)
    return best_cat if scores[best_cat] > 0 else default_cat


def parse_date(entry) -> str:
    if hasattr(entry, "published_parsed") and entry.published_parsed:
        return datetime(*entry.published_parsed[:6]).strftime("%Y-%m-%d")
    if hasattr(entry, "updated_parsed") and entry.updated_parsed:
        return datetime(*entry.updated_parsed[:6]).strftime("%Y-%m-%d")
    return datetime.utcnow().strftime("%Y-%m-%d")


def main():
    articles = []
    seen_links = set()

    for feed_info in FEEDS:
        parsed = feedparser.parse(feed_info["url"])
        for entry in parsed.entries[:10]:
            link = entry.get("link", "").strip()
            title = html.unescape(entry.get("title", "")).strip()
            if not link or not title or link in seen_links:
                continue
            seen_links.add(link)

            raw_summary = entry.get("summary") or entry.get("description") or ""
            summary = clean_html(raw_summary)
            category = detect_category(title, summary, feed_info["default_cat"])
            date_str = parse_date(entry)

            articles.append({
                "titre": title,
                "date": date_str,
                "source": feed_info["name"],
                "categorie": category,
                "resume": summary,
                "lien": link
            })

    # Tri du plus récent au plus ancien
    articles.sort(key=lambda x: x["date"], reverse=True)
    articles = articles[:MAX_ARTICLES]

    output = {
        "updated_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        "articles": articles
    }

    with open("veille.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"{len(articles)} articles enregistrés dans veille.json")


if __name__ == "__main__":
    main()
