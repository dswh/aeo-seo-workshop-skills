#!/usr/bin/env python3
"""
Validate JSON-LD schema against required-field rules for the most common types.

This is a pragmatic validator - it covers Google's documented rich-result requirements
for the dozen highest-value types. For exhaustive validation, use Google's Rich Results Test
or the schema.org validator after deploy.

Usage:
    python validate_schema.py <input_file>          # JSON file with one block or a list
    python validate_schema.py <input_file> --strict # Treat warnings as failures
"""

import argparse
import json
import re
import sys
from typing import Any

ISO_DATE_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}"               # YYYY-MM-DD
    r"(T\d{2}:\d{2}(:\d{2}(\.\d+)?)?"   # optional Thh:mm[:ss[.fff]]
    r"(Z|[+-]\d{2}:?\d{2})?"            # optional timezone (Z, +HHMM, +HH:MM, or none)
    r")?$"
)
ABS_URL_RE = re.compile(r"^https?://", re.IGNORECASE)

# (required, recommended)
RULES = {
    "Article": (
        ["headline", "author", "datePublished", "image"],
        ["dateModified", "publisher", "description", "mainEntityOfPage"],
    ),
    "BlogPosting": (
        ["headline", "author", "datePublished", "image"],
        ["dateModified", "publisher", "description"],
    ),
    "NewsArticle": (
        ["headline", "author", "datePublished", "image"],
        ["dateModified", "publisher", "description"],
    ),
    "Product": (
        ["name", "image"],
        ["description", "brand", "sku", "offers", "aggregateRating", "review"],
    ),
    "Offer": (
        ["price", "priceCurrency", "availability", "url"],
        ["priceValidUntil", "itemCondition"],
    ),
    "FAQPage": (
        ["mainEntity"],
        [],
    ),
    "Question": (
        ["name", "acceptedAnswer"],
        [],
    ),
    "Answer": (
        ["text"],
        [],
    ),
    "HowTo": (
        ["name", "step"],
        ["description", "image", "totalTime", "estimatedCost", "supply", "tool"],
    ),
    "HowToStep": (
        ["text"],
        ["name", "image", "url"],
    ),
    "Recipe": (
        ["name", "image", "recipeIngredient", "recipeInstructions"],
        ["description", "author", "datePublished", "nutrition", "totalTime"],
    ),
    "Event": (
        ["name", "startDate", "location"],
        ["endDate", "description", "image", "offers", "performer", "organizer"],
    ),
    "VideoObject": (
        ["name", "description", "thumbnailUrl", "uploadDate"],
        ["duration", "contentUrl", "embedUrl"],
    ),
    "LocalBusiness": (
        ["name", "address", "telephone"],
        ["openingHoursSpecification", "image", "priceRange", "geo", "url"],
    ),
    "Organization": (
        ["name", "url"],
        ["logo", "sameAs", "contactPoint", "address"],
    ),
    "Person": (
        ["name"],
        # Trimmed: only `url` and `sameAs` are real Google Rich Results recommendations
        # for an article author. The previous list (image, jobTitle, worksFor) was
        # noisy on every BlogPosting and diluted the signal.
        ["url", "sameAs"],
    ),
    "WebSite": (
        ["name", "url"],
        ["potentialAction"],
    ),
    "BreadcrumbList": (
        ["itemListElement"],
        [],
    ),
    "JobPosting": (
        ["title", "description", "datePosted", "hiringOrganization", "jobLocation"],
        ["validThrough", "employmentType", "baseSalary"],
    ),
    "SoftwareApplication": (
        ["name"],
        ["applicationCategory", "operatingSystem", "offers", "aggregateRating",
         "description", "url", "image", "featureList"],
    ),
    "MobileApplication": (
        ["name"],
        ["applicationCategory", "operatingSystem", "offers", "aggregateRating",
         "description", "url"],
    ),
    "WebApplication": (
        ["name"],
        ["applicationCategory", "offers", "aggregateRating", "description", "url"],
    ),
}


def collect_items(block: Any) -> list[dict]:
    """Flatten a block into a list of typed items, expanding @graph and
    auto-unwrapping the extract_schema.py output shape:
        {url, json_ld_blocks: [{ok: True, data: {...}}, ...], types_found, ...}
    """
    items = []
    if isinstance(block, list):
        for b in block:
            items.extend(collect_items(b))
    elif isinstance(block, dict):
        # extract_schema.py wrapper -> recurse into each block's `data`
        if "json_ld_blocks" in block and isinstance(block["json_ld_blocks"], list):
            for b in block["json_ld_blocks"]:
                if isinstance(b, dict) and b.get("ok") and "data" in b:
                    items.extend(collect_items(b["data"]))
            return items
        # generate_schema.py wrapper -> {blocks: [...]}
        if "blocks" in block and isinstance(block["blocks"], list):
            return collect_items(block["blocks"])
        if "@graph" in block and isinstance(block["@graph"], list):
            for g in block["@graph"]:
                items.extend(collect_items(g))
        else:
            items.append(block)
    return items


def has_field(item: dict, field: str) -> bool:
    val = item.get(field)
    if val is None or val == "":
        return False
    if isinstance(val, str) and val.startswith("REPLACE_ME"):
        return False
    return True


def validate_item(item: dict, path: str = "") -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    type_val = item.get("@type")
    types = type_val if isinstance(type_val, list) else [type_val] if type_val else []
    if not types:
        errors.append(f"{path}: missing @type")
        return errors, warnings

    for t in types:
        rule = RULES.get(t)
        if not rule:
            warnings.append(f"{path}: no validation rule for @type='{t}' (skipping)")
            continue
        required, recommended = rule
        for req in required:
            if not has_field(item, req):
                errors.append(f"{path or t}: missing required field '{req}'")
        for rec in recommended:
            if not has_field(item, rec):
                warnings.append(f"{path or t}: recommended field '{rec}' missing")

    # Cross-type checks
    for date_field in ("datePublished", "dateModified", "uploadDate", "startDate", "endDate", "datePosted", "validThrough"):
        v = item.get(date_field)
        if isinstance(v, str) and not ISO_DATE_RE.match(v):
            errors.append(f"{path}: '{date_field}'='{v}' is not ISO 8601")
    for url_field in ("url", "image", "logo", "thumbnailUrl", "contentUrl", "embedUrl", "mainEntityOfPage"):
        v = item.get(url_field)
        if isinstance(v, str) and v and not ABS_URL_RE.match(v) and not v.startswith("REPLACE_ME"):
            warnings.append(f"{path}: '{url_field}'='{v}' should be an absolute URL")

    # BreadcrumbList: positions must start at 1 and be sequential
    if "BreadcrumbList" in types:
        items = item.get("itemListElement") or []
        if isinstance(items, list):
            positions = []
            for el in items:
                if isinstance(el, dict):
                    positions.append(el.get("position"))
            expected = list(range(1, len(positions) + 1))
            if positions != expected:
                errors.append(f"{path}: BreadcrumbList positions must be 1..N sequential; got {positions}")

    # Eligibility gate: refuse to emit blocks that can't earn rich results.
    if "FAQPage" in types:
        main = item.get("mainEntity") or []
        if not isinstance(main, list):
            main = [main]
        questions = [m for m in main if isinstance(m, dict) and "Question" in (m.get("@type") or "")]
        unique_qs = {(q.get("name") or "").strip().lower() for q in questions}
        unique_qs.discard("")
        if len(unique_qs) < 3:
            errors.append(f"{path}: ELIGIBILITY FAQPage requires >=3 unique Question/Answer pairs "
                          f"(found {len(unique_qs)} unique). Google won't render rich results below this threshold.")
        for q in questions:
            ans = q.get("acceptedAnswer") or {}
            text = (ans.get("text") if isinstance(ans, dict) else None) or ""
            if not text or len(text.strip()) < 20:
                errors.append(f"{path}: ELIGIBILITY FAQPage Question has empty or sub-20-char acceptedAnswer.text "
                              f"(question='{(q.get('name') or '')[:60]}'); rich results require a real answer.")
                break

    if "Product" in types:
        offers = item.get("offers")
        offer_items = offers if isinstance(offers, list) else ([offers] if isinstance(offers, dict) else [])
        any_complete = False
        for o in offer_items:
            if not isinstance(o, dict):
                continue
            has_price = has_field(o, "price") or has_field(o, "lowPrice") or has_field(o, "highPrice")
            has_avail = has_field(o, "availability")
            if has_price and has_avail:
                any_complete = True
                break
        if not any_complete:
            errors.append(f"{path}: ELIGIBILITY Product must include an Offer with both `price` "
                          f"(or low/highPrice) and `availability`. Google's product rich results require both.")

    if "HowTo" in types:
        steps = item.get("step") or []
        if not isinstance(steps, list):
            steps = [steps]
        if len(steps) < 2:
            errors.append(f"{path}: ELIGIBILITY HowTo requires at least 2 steps (found {len(steps)}).")

    if "Recipe" in types:
        ings = item.get("recipeIngredient") or []
        instr = item.get("recipeInstructions") or []
        if isinstance(ings, str):
            ings = [ings]
        if not isinstance(instr, list):
            instr = [instr] if instr else []
        if len(ings) < 1 or len(instr) < 1:
            errors.append(f"{path}: ELIGIBILITY Recipe must have at least 1 ingredient and 1 instruction step.")

    if "VideoObject" in types:
        if not (has_field(item, "contentUrl") or has_field(item, "embedUrl")):
            errors.append(f"{path}: ELIGIBILITY VideoObject requires `contentUrl` or `embedUrl`.")
        if not has_field(item, "thumbnailUrl"):
            errors.append(f"{path}: ELIGIBILITY VideoObject requires a real `thumbnailUrl`.")

    # JobPosting.employmentType enum check
    if "JobPosting" in types:
        et = item.get("employmentType")
        if et:
            valid = {"FULL_TIME", "PART_TIME", "CONTRACTOR", "TEMPORARY",
                     "INTERN", "VOLUNTEER", "PER_DIEM", "OTHER"}
            ets = et if isinstance(et, list) else [et]
            for v in ets:
                if v not in valid:
                    warnings.append(f"{path}: employmentType '{v}' not in {sorted(valid)}")

    # Recurse into common nested structures
    for nested_field in ("author", "publisher", "brand", "offers", "address", "geo",
                         "acceptedAnswer", "mainEntity", "step", "itemListElement",
                         "hiringOrganization", "jobLocation", "performer", "organizer",
                         "contactPoint"):
        nested = item.get(nested_field)
        if isinstance(nested, dict):
            e, w = validate_item(nested, path=f"{path}.{nested_field}" if path else nested_field)
            errors.extend(e)
            warnings.extend(w)
        elif isinstance(nested, list):
            for i, n in enumerate(nested):
                if isinstance(n, dict):
                    e, w = validate_item(n, path=f"{path}.{nested_field}[{i}]" if path else f"{nested_field}[{i}]")
                    errors.extend(e)
                    warnings.extend(w)

    return errors, warnings


def main():
    p = argparse.ArgumentParser()
    p.add_argument("input_file")
    p.add_argument("--strict", action="store_true")
    args = p.parse_args()

    with open(args.input_file) as f:
        data = json.load(f)

    items = collect_items(data)
    if not items:
        print("No items found", file=sys.stderr)
        sys.exit(2)

    all_errors, all_warnings = [], []
    for i, item in enumerate(items):
        e, w = validate_item(item, path=f"item[{i}]:{item.get('@type', '?')}")
        all_errors.extend(e)
        all_warnings.extend(w)

    # ASCII-only console output - Windows cp1252 can't encode emoji, which
    # was crashing this script after a successful validation in the test run.
    print(f"Validated {len(items)} item(s)")
    print(f"Errors: {len(all_errors)} | Warnings: {len(all_warnings)}")
    for e in all_errors:
        print(f"  [ERR]  {e}")
    for w in all_warnings:
        print(f"  [WARN] {w}")

    failed = bool(all_errors) or (args.strict and bool(all_warnings))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
