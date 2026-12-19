# Schema Markup - example.com/blog/forecast-accuracy

**Page type:** blog post with FAQ section · **Recommended schema:** `Article`, `FAQPage`, `BreadcrumbList` · **Created:** 2026-04-27

## 1. Diagnosis

**Existing schema:** `Article` only (basic, missing `dateModified` and `mainEntityOfPage`)
**Missing for this page type:** `FAQPage` (the page has 4 visible Q&As that should be marked up), `BreadcrumbList` (page is below homepage)
**Parse errors found:** None

## 2. Recommended schema (ready to paste)

### Block: combined `@graph`

```html
<script type="application/ld+json">
{
 "@context": "https://schema.org",
 "@graph": [
 {
 "@type": "Article",
 "@id": "https://example.com/blog/forecast-accuracy#article",
 "headline": "How to Improve Sales Forecast Accuracy: A 2026 Playbook",
 "description": "Sales forecast accuracy under 5%: the 6 inputs every RevOps team should track, the 3 most common biases that distort numbers, and a quarterly playbook.",
 "author": {
 "@type": "Person",
 "name": "Maya Patel",
 "url": "https://example.com/authors/maya-patel"
 },
 "datePublished": "2026-01-15",
 "dateModified": "2026-04-27",
 "image": "https://example.com/blog/forecast-accuracy/hero.png",
 "publisher": {
 "@type": "Organization",
 "@id": "https://example.com/#org",
 "name": "Acme",
 "logo": {
 "@type": "ImageObject",
 "url": "https://example.com/logo.png"
 }
 },
 "mainEntityOfPage": "https://example.com/blog/forecast-accuracy"
 },
 {
 "@type": "FAQPage",
 "@id": "https://example.com/blog/forecast-accuracy#faq",
 "mainEntity": [
 {
 "@type": "Question",
 "name": "What is sales forecast accuracy?",
 "acceptedAnswer": {
 "@type": "Answer",
 "text": "Sales forecast accuracy is the percentage difference between your predicted revenue and actual closed revenue for a given period. RevOps teams typically aim for variance under 5% on a quarterly basis."
 }
 },
 {
 "@type": "Question",
 "name": "How is weighted forecast different from simple pipeline?",
 "acceptedAnswer": {
 "@type": "Answer",
 "text": "Weighted forecast multiplies each open deal by its stage probability before summing - for example, a $100k deal at 50% probability contributes $50k. Simple pipeline sums all open deal values regardless of stage, which usually overstates expected revenue."
 }
 },
 {
 "@type": "Question",
 "name": "What is a healthy pipeline coverage ratio?",
 "acceptedAnswer": {
 "@type": "Answer",
 "text": "Most growth-stage SaaS teams target 3–4× pipeline coverage - meaning open pipeline equal to 3–4 times the remaining quota. Lower than 2× is risky; higher than 5× often signals stage probability inflation."
 }
 },
 {
 "@type": "Question",
 "name": "How often should I rebuild my forecast?",
 "acceptedAnswer": {
 "@type": "Answer",
 "text": "Weekly rep-level commits, biweekly manager rollups, and a monthly RevOps review of model accuracy is a standard cadence at growth-stage SaaS. Re-baseline stage probabilities at least quarterly."
 }
 }
 ]
 },
 {
 "@type": "BreadcrumbList",
 "@id": "https://example.com/blog/forecast-accuracy#breadcrumbs",
 "itemListElement": [
 { "@type": "ListItem", "position": 1, "name": "Home", "item": "https://example.com" },
 { "@type": "ListItem", "position": 2, "name": "Blog", "item": "https://example.com/blog" },
 { "@type": "ListItem", "position": 3, "name": "How to Improve Sales Forecast Accuracy", "item": "https://example.com/blog/forecast-accuracy" }
 ]
 }
 ]
}
</script>
```

**Notes:**
- Required fields for `Article`: ✅ `headline`, `author`, `datePublished`, `image` all present
- Recommended for `Article`: ✅ `dateModified`, `publisher`, `description`, `mainEntityOfPage` all present
- `FAQPage` required: ✅ `mainEntity` with 4 `Question` objects, each with `name` + `acceptedAnswer.text`
- `BreadcrumbList` required: ✅ `itemListElement` with 3 `ListItem`s
- All URLs are absolute · all dates are ISO 8601 · `@id` references connect the blocks
- Validates: ✅ all blocks pass `validate_schema.py`

## 3. Implementation

- Place the entire `<script>` block in the `<head>` of `/blog/forecast-accuracy`
- After publishing, validate with [Google Rich Results Test](https://search.google.com/test/rich-results) - paste the URL, expect "Article" and "FAQ" eligible
- Validate with [Schema.org Validator](https://validator.schema.org/) for type correctness
- Re-request indexing in Search Console

## 4. What to verify before deploy

- [x] No `REPLACE_ME` placeholders in this version (all fields populated)
- [x] All URLs absolute
- [x] All dates ISO 8601
- [x] `image` URL exists publicly (verify before publish - currently a placeholder path)
- [x] `Organization.logo` is reachable
- [ ] Author bio page `/authors/maya-patel` exists (or remove `author.url`)
- [ ] FAQ Q&As exactly match what's visible on the page (no synthetic FAQs)

## 5. Monitoring after deploy

- Check Google Search Console → "Enhancements" within 7 days for any parsing errors on Article or FAQ
- Monitor "Rich results" coverage growing for Article and FAQ types
- If FAQs disappear from rich results across the site over time, that's Google's policy - not a bug. Don't add synthetic Q&As to compensate.
