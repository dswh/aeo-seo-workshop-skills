# Fix snippets

Copy-paste fixes for the 20 most common findings. Adapt to the user's framework (Next.js, WordPress, etc.) when generating the final report.

## 1. Missing or weak `<title>`

```html
<title>Primary keyword | Brand - Specific value prop (≤ 60 chars)</title>
```

Pattern: `[primary intent] | [brand] - [differentiator]`. Avoid the brand-first pattern unless the brand is the primary search.

## 2. Missing meta description

```html
<meta name="description" content="One sentence stating the page's value to the reader, with the primary keyword and a clear next step. 70–160 chars." />
```

## 3. Multiple H1 tags

Pick one - usually the page topic. Demote the others to `<h2>`.

```html
<h1>Page topic</h1>
<h2>Section heading (was h1)</h2>
```

## 4. `noindex` accidentally in production

```html
<!-- BEFORE -->
<meta name="robots" content="noindex, nofollow" />

<!-- AFTER -->
<meta name="robots" content="index, follow" />
<!-- Or simply remove the tag - index/follow is the default. -->
```

Also check the `X-Robots-Tag` HTTP header.

## 5. Self-referencing canonical missing

```html
<link rel="canonical" href="https://example.com/exact-current-url" />
```

Use the absolute URL. Never point a canonical at a 404 or a different page.

## 6. Missing viewport

```html
<meta name="viewport" content="width=device-width, initial-scale=1" />
```

## 7. Missing `<html lang>`

```html
<html lang="en">
```

## 8. Missing Open Graph tags

```html
<meta property="og:title" content="Page title (≤ 60 chars)" />
<meta property="og:description" content="One-sentence description (≤ 160 chars)" />
<meta property="og:image" content="https://example.com/og-image.png" />
<meta property="og:url" content="https://example.com/page" />
<meta property="og:type" content="website" />
```

OG image should be 1200×630, < 1 MB.

## 9. Twitter card

```html
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="..." />
<meta name="twitter:description" content="..." />
<meta name="twitter:image" content="https://example.com/og-image.png" />
```

## 10. Missing alt text

```html
<img src="hero.webp" alt="Description of the image content (5–12 words)" width="1200" height="630" />
```

For decorative images: `alt=""` (empty, but present).

## 11. Slow LCP image

```html
<img
 src="hero.webp"
 alt="..."
 width="1200"
 height="630"
 loading="eager"
 fetchpriority="high"
/>
```

Avoid `loading="lazy"` on the LCP image. Always set `width` and `height` to prevent CLS.

## 12. Render-blocking JS

```html
<script src="non-critical.js" defer></script>
<!-- Or async if order doesn't matter -->
<script src="analytics.js" async></script>
```

## 13. Article schema (minimum)

```html
<script type="application/ld+json">
{
 "@context": "https://schema.org",
 "@type": "Article",
 "headline": "Title of the article",
 "author": { "@type": "Person", "name": "Author Name" },
 "datePublished": "2026-01-15",
 "dateModified": "2026-04-20",
 "image": "https://example.com/hero.png",
 "publisher": {
 "@type": "Organization",
 "name": "Brand",
 "logo": { "@type": "ImageObject", "url": "https://example.com/logo.png" }
 }
}
</script>
```

## 14. FAQPage schema (minimum)

```html
<script type="application/ld+json">
{
 "@context": "https://schema.org",
 "@type": "FAQPage",
 "mainEntity": [
 {
 "@type": "Question",
 "name": "Question 1?",
 "acceptedAnswer": { "@type": "Answer", "text": "Direct, complete answer." }
 }
 ]
}
</script>
```

## 15. Product schema (minimum)

```html
<script type="application/ld+json">
{
 "@context": "https://schema.org",
 "@type": "Product",
 "name": "Product name",
 "image": "https://example.com/product.png",
 "description": "Short description",
 "sku": "SKU-123",
 "brand": { "@type": "Brand", "name": "Brand" },
 "offers": {
 "@type": "Offer",
 "price": "29.00",
 "priceCurrency": "USD",
 "availability": "https://schema.org/InStock",
 "url": "https://example.com/product"
 }
}
</script>
```

## 16. Hreflang block (minimum, reciprocal)

On every language version, include the same block:

```html
<link rel="alternate" hreflang="en" href="https://example.com/en/page" />
<link rel="alternate" hreflang="es" href="https://example.com/es/page" />
<link rel="alternate" hreflang="x-default" href="https://example.com/en/page" />
```

## 17. Mixed content

Find every `http://` reference and replace with `https://` or a protocol-relative `//`. Use a CSP `upgrade-insecure-requests` directive as a backstop.

## 18. Long redirect chain

Audit your redirect rules; collapse `A → B → C` to `A → C`. Update internal links to point at C directly.

## 19. Orphan page (no internal links pointing to it)

Add 2–3 contextual internal links from related pages. Use the page's primary intent as anchor text. Delegate to `internal-linking-optimizer` for site-wide patterns.

## 20. Page weight bloat

- Convert images to WebP/AVIF
- Lazy-load below-the-fold images
- Remove unused CSS/JS (look for `coverage` in DevTools)
- Replace heavy JS libs with lighter alternatives where possible
