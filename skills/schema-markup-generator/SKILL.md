---
name: schema-markup-generator
description: "Use when the user wants JSON-LD structured data for a page - to generate fresh schema, validate existing schema, or recommend the right schema type for a page. Triggers on requests like \"add schema to this page\", \"generate JSON-LD for X\", \"validate this schema\", \"what schema should this page have\", \"rich results for [URL]\". Detects existing schema, recommends the right types, generates valid JSON-LD blocks, and validates required fields."
---

# Schema Markup Generator & Validator

Generates valid JSON-LD schema for a page and validates existing schema against required-field rules. Schema is one of the highest-leverage on-page SEO levers - it powers rich results, knowledge panels, and gives search engines explicit type information about your content.

## When to use

- A page has no schema and needs it (most common)
- A page has schema but rich results aren't appearing (validate)
- The user is asking what schema type fits a page they describe
- Pre-launch QA on a new page
- After running `technical-seo-audit` and the schema section flagged gaps

## Inputs

Required:
- **URL** OR **page-type description + content** (the user can paste content or describe the page)

Optional:
- **Brand / product context** - read any brand or product documentation available in the workspace for accurate `Organization`, `Product`, and `Person` (author) blocks. If none exists, run `_shared/fetch_brand_context.py` against the homepage to capture brand name, logo URL, social profiles (`sameAs`), and product listings live.
- **Country / language** for locale-specific blocks like `LocalBusiness`

**Always pull fresh data.** Re-fetch the target URL on every run so the generated schema matches the current page (titles, dates, prices, FAQs change). Never reuse schema from a previous session.

## Steps

1. **Fetch a fresh brand-context snapshot** if no brand or product documentation is loaded in the workspace:

 ```bash
 python _shared/fetch_brand_context.py https://<domain> --out brand.json
 ```

 Use the resulting `brand.json` to populate `Organization`, `sameAs`, and `logo` fields with current values rather than `REPLACE_ME` placeholders.

2. **If a URL is provided, extract existing schema:**

 ```bash
 python scripts/extract_schema.py <url> --out existing.json
 ```

 Output: list of JSON-LD blocks already on the page, parsed types, parse errors.

3. **Determine the right schema type(s)** for the page. Use `references/schema-types.md` to map page intent → type:
 - Blog post / article → `Article` (or `BlogPosting`, `NewsArticle`)
 - Product page → `Product` + `Offer`
 - FAQ section anywhere → `FAQPage`
 - How-to guide → `HowTo`
 - Pricing page → `Product` with multiple `Offer`s, or `Service`
 - Local business page → `LocalBusiness` (or a sub-type: `Restaurant`, `Dentist`, etc.)
 - Homepage / about page → `Organization` + `WebSite`
 - Person / author page → `Person`
 - Event page → `Event`
 - Recipe → `Recipe`
 - Video page → `VideoObject`
 - Breadcrumb navigation → `BreadcrumbList` (almost always include this)
 - Job posting → `JobPosting`

 Multiple types per page are common (e.g., an article can have `Article` + `FAQPage` + `BreadcrumbList`).

4. **Generate the JSON-LD** for each recommended type, pulling real data:
 - From the URL fetch (title, description, dates, images, headings, FAQs)
 - From any brand documentation in the workspace OR the fresh `brand.json` from step 1 for the `Organization` block (legal name, logo URL, `sameAs` profiles)
 - From any product documentation in the workspace OR the supporting product pages discovered in `brand.json` for `Product` blocks (pricing, SKU, brand name)
 - Mark any field that would need user input as `"REPLACE_ME: <description>"` so they're easy to grep for and fill

5. **Validate** the generated schema:

 ```bash
 python scripts/validate_schema.py output.json
 ```

 Checks: JSON parses, required fields present per type, recommended fields flagged, URL/date formats correct.

6. **Output** the final schema with implementation notes using the template below.

## Output format

ALWAYS use this exact template:

```markdown
# Schema Markup - [Page or URL]

**Page type:** [page type] · **Recommended schema:** [list of types] · **Created:** YYYY-MM-DD

## 1. Diagnosis

**Existing schema:** [list types found, or "None"]
**Missing for this page type:** [list]
**Parse errors found:** [list, or "None"]

## 2. Recommended schema (ready to paste)

### Block 1: [SchemaType]

```html
<script type="application/ld+json">
{
 "@context": "https://schema.org",
 "@type": "[Type]",
 ...
}
</script>
```

**Notes:**
- Required fields: ✅ all present
- Recommended fields: ⚠️ [field X] left as `REPLACE_ME` - fill before publish
- Validates against schema.org [Type]: ✅

### Block 2: [SchemaType]

[same format]

## 3. Implementation

- Place each `<script type="application/ld+json">` block in the `<head>` of the page (or right before `</body>` - both work)
- Multiple blocks on one page are fine; either separate blocks or use `@graph` to combine
- After publishing, validate with [Google Rich Results Test](https://search.google.com/test/rich-results) and [Schema.org Validator](https://validator.schema.org/)
- Re-request indexing in Search Console for fastest pickup

## 4. What to verify before deploy

- [ ] Every `REPLACE_ME` placeholder filled
- [ ] All URLs are absolute (https://...) - no relative paths in JSON-LD
- [ ] Dates are ISO 8601 (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SSZ)
- [ ] Images referenced exist and are publicly reachable (no localhost / staging URLs)
- [ ] `@type` values match documented schema.org types exactly (case-sensitive)
- [ ] Removed any test/placeholder data from previous templates

## 5. Monitoring after deploy

- Check Google Search Console → "Enhancements" within 7 days for parsing errors
- Monitor "Rich results" coverage growing for the page type
- If you see warnings vs errors: warnings won't block rich results, but fix them in the next sprint
```

## Schema generation rules

When generating, follow these rules:
- **Always use JSON-LD** (not Microdata or RDFa) - it's Google's preferred format and easier to maintain.
- **Include `BreadcrumbList`** on any page below the homepage - it's universally helpful and rarely wrong.
- **Use `@graph`** when the page has 3+ schema types so they share the same context.
- **`url` and `image` must be absolute URLs.** A common bug.
- **`datePublished` and `dateModified` must be ISO 8601.**
- **`author` should be a `Person` object with at least `name` and ideally `url`.**
- **`Organization.logo` must be a 112×112 minimum, square, on transparent or solid background.**
- **For `Product`, always include `Offer` with `priceCurrency` and `availability` enums** (`https://schema.org/InStock`, etc.).
- **For `FAQPage`, only include questions the page actually answers** - Google penalizes synthetic FAQs.
- **Never include schema for content not visible on the page** (Google's spam guideline).

## Output guarantees

- Every generated block parses as valid JSON.
- Every block contains all schema.org required fields for its `@type`.
- Any unfillable field is marked `REPLACE_ME: <description>` for easy grep.
- The implementation notes name the exact tools to validate with after deploy.
- The skill never invents data (e.g., fake reviews, fake aggregateRating) - those require real source data.

## References

- `references/schema-types.md` - full mapping of page type → schema type, with required vs recommended fields
- `references/required-fields.md` - required fields per common type with examples
- `references/templates/` - clean JSON-LD templates for the 12 most common types
- `examples/article-with-faq.md` - full example of a multi-type page
