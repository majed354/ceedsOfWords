#!/usr/bin/env python3
"""Find existing family candidates before adding a proposed word or root.

This finds textual evidence, not etymological proof. Review the cited dictionaries
before attaching a word or merging families. Outsiders are reported separately.
"""
import argparse
import json
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[1]


def normalize(value):
    value = unicodedata.normalize("NFKD", str(value)).casefold()
    value = "".join(c for c in value if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w]+", " ", value).split())


def contains(value, term):
    term = normalize(term)
    return bool(term) and f" {term} " in f" {normalize(value)} "


def audit(families, word, origins, exclude=()):
    results = []
    for family in families:
        if family["id"] in exclude:
            continue
        reasons = []
        for field in ("root", "latin"):
            for origin in origins:
                if contains(family.get(field, ""), origin):
                    reasons.append({"kind": "origin-label", "field": field, "term": origin})
        members = [("main", w["w"]) for w in family["words"]]
        members += [("branch", w[0]) for w in family.get("branches", [])]
        members += [("more", w["w"]) for w in family.get("more", [])]
        members += [("kin", w) for item in family.get("more", []) for w in item.get("kin", [])]
        members += [("outsider", w["w"]) for w in family.get("outsiders", [])]
        for kind, value in members:
            if normalize(value) == normalize(word):
                reasons.append({"kind": kind, "word": value})
        # Include historical forms hidden in word documentation or outsider notes.
        text = json.dumps(family, ensure_ascii=False)
        for term in [word, *origins]:
            if contains(text, term):
                reasons.append({"kind": "text-reference", "term": term})
        if reasons:
            results.append({"id": family["id"], "root": family["root"],
                            "origin": family.get("latin", ""),
                            "section": family["section"], "evidence": reasons})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("word")
    parser.add_argument("--origin", action="append", default=[], help="Repeat for historical spelling variants")
    parser.add_argument("--exclude-family", action="append", default=[])
    args = parser.parse_args()
    families = []
    for name in ("families", "additions"):
        families.extend(json.loads((ROOT / "src" / f"{name}.json").read_text()))
    result = {"word": args.word, "origins": args.origin,
              "notice": "مرشحون للفحص؛ تطابق النص لا يثبت القرابة، وoutsider ليس عضوًا في العائلة.",
              "candidates": audit(families, args.word, args.origin, args.exclude_family)}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
