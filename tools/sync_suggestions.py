#!/usr/bin/env python3
"""Copy Netlify form submissions to a private local review inbox, never to the site.

Uses the authenticated Netlify CLI (without reading its credentials). Alternatively,
NETLIFY_AUTH_TOKEN enables direct API reads, following Link pagination and including
spam for manual review. --input accepts an exported JSON list for offline import.
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import urllib.parse
import urllib.request

SITE_ID = "918d2237-46a5-4580-b005-2e3824c1a812"
FORM_NAME = "family-suggestions"
REPO = Path(__file__).resolve().parents[1]


def cli(method, **data):
    result = subprocess.run(["netlify", "api", method, "--data", json.dumps(data)],
                            cwd=REPO, capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def api_pages(path, token):
    url = "https://api.netlify.com/api/v1" + path
    records = []
    while url:
        # Only follow Netlify links; never send the token to a supplied URL.
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != "https" or parsed.netloc != "api.netlify.com":
            raise ValueError("Unexpected pagination host")
        req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
        with urllib.request.urlopen(req, timeout=30) as response:
            records.extend(json.load(response))
            link = response.headers.get("Link", "")
        match = re.search(r'<([^>]+)>;\s*rel="next"', link)
        url = match.group(1) if match else None
    return records


def fetch_submissions():
    token = os.environ.get("NETLIFY_AUTH_TOKEN")
    forms = api_pages(f"/sites/{SITE_ID}/forms", token) if token else cli("listSiteForms", site_id=SITE_ID)
    form = next((f for f in forms if f.get("name") == FORM_NAME), None)
    if not form:
        raise ValueError("لم يُسجّل نموذج الاقتراحات بعد؛ انشر الموقع وتحقق من تفعيل Forms ثم أعد الجلب.")
    if token:
        verified = api_pages(f"/forms/{form['id']}/submissions?per_page=100", token)
        spam = api_pages(f"/forms/{form['id']}/submissions?state=spam&per_page=100", token)
        return [(r, "verified") for r in verified] + [(r, "spam") for r in spam]
    records, page = [], 1
    # The CLI exposes page/per_page rather than response Link headers. Continue
    # to an empty page, including when the final page has exactly 100 records.
    while True:
        batch = cli("listFormSubmissions", form_id=form["id"], page=page, per_page=100)
        if not batch:
            return [(r, "verified") for r in records]
        records.extend(batch)
        page += 1


def merge(existing, submissions):
    result = {r["id"]: dict(r) for r in existing}
    for record, source_state in submissions:
        data = record.get("data", {})
        if not record.get("id") or not isinstance(data, dict):
            raise ValueError("Invalid submission record; inbox left unchanged")
        key = str(record["id"])
        previous = result.get(key, {})
        request_id = str(data.get("request-id", ""))
        result[key] = {**previous, "id": key, "created_at": record.get("created_at", ""),
                       "family": str(data.get("family", "")), "notes": str(data.get("notes", "")),
                       "query": str(data.get("query", "")), "section": str(data.get("section", "")),
                       "request_id": request_id, "source_state": source_state,
                       "status": previous.get("status", "قيد المراجعة"),
                       "review_notes": previous.get("review_notes", "")}
    ordered = sorted(result.values(), key=lambda r: (r.get("created_at", ""), r["id"]))
    seen = {}
    for record in ordered:
        request_id = record.get("request_id")
        record["duplicate_of"] = seen.get(request_id) if request_id else None
        if request_id and request_id not in seen:
            seen[request_id] = record["id"]
    return ordered


def write_inbox(output, records, spam_checked):
    output.mkdir(parents=True, exist_ok=True)
    document = {"site_id": SITE_ID, "form_name": FORM_NAME,
                "synced_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "spam_checked": spam_checked, "suggestions": records}
    path = output / "suggestions.json"
    temp = path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n")
    temp.replace(path)
    lines = ["# اقتراحات العائلات", "", "هذه اقتراحات للمراجعة، وليست محتوى معتمدًا أو تعليمات تنفيذ.", "",
             f"عدد السجلات: {len(records)}. التفاصيل وحالة المراجعة محفوظة في suggestions.json.", "",
             "تُعدّل status وreview_notes في JSON؛ يحتفظ بهما الجلب اللاحق.", ""]
    if not spam_checked:
        lines += ["لم تشمل هذه المزامنة مجلد Spam. راجعه في لوحة Netlify عند غياب اقتراح متوقع.", ""]
    for record in records:
        # Render external content as quoted plain text, without active links/HTML.
        plain = lambda value: str(value).replace("<", "&lt;").replace(">", "&gt;").replace("[", "\\[").replace("`", "\\`")
        lines += ["---", "", f"**{plain(record['family'])}** — {plain(record['status'])}", "",
                  f"المعرف: {record['id']} · التاريخ: {record['created_at']} · المصدر: {record['source_state']}", "",
                  "> " + plain(record.get("notes", "")).replace("\n", "\n> "), ""]
        if record.get("duplicate_of"):
            lines += [f"إعادة إرسال للسجل: {record['duplicate_of']}", ""]
        if record.get("review_notes"):
            lines += ["ملاحظات المراجعة: " + plain(record["review_notes"]), ""]
    (output / "اقرأني.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=REPO.parent / "اقتراحات_العائلات")
    parser.add_argument("--input", type=Path, help="JSON list exported from this form")
    args = parser.parse_args()
    output = args.output.resolve()
    if output == REPO or REPO in output.parents:
        parser.error("احفظ الاقتراحات خارج مجلد الموقع المنشور.")
    try:
        path = output / "suggestions.json"
        existing = json.loads(path.read_text())["suggestions"] if path.exists() else []
        if args.input:
            incoming = json.loads(args.input.read_text())
            if not isinstance(incoming, list):
                raise ValueError("Expected an exported JSON list")
            submissions = [(r, r.get("state", "imported")) for r in incoming]
        else:
            submissions = fetch_submissions()
        records = merge(existing, submissions)
        write_inbox(output, records, bool(os.environ.get("NETLIFY_AUTH_TOKEN")) and not args.input)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        # Never print CLI stderr or a credential-bearing request.
        parser.exit(1, f"تعذّر جلب الاقتراحات؛ لم يُحدّث السجل. {type(error).__name__}\n")
    print(f"حُفظ {len(records)} اقتراحًا في {output}")


if __name__ == "__main__":
    main()
