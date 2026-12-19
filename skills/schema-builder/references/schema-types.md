# Schema Types - Page Type Mapping

Map a page's purpose to the right schema. Multiple types per page is normal - combine with `@graph`.

## Quick lookup

| Page type | Primary schema | Add-ons (commonly) |
|---|---|---|
| Blog post / article | `Article` (or `BlogPosting`, `NewsArticle`) | `BreadcrumbList`, `FAQPage` (if FAQ section) |
| Product page (single product) | `Product` + `Offer` | `BreadcrumbList`, `AggregateRating`, `Review` |
| Pricing page (one product, multiple plans) | `Product` with multiple `Offer` | `BreadcrumbList`, `FAQPage` |
| Pricing page (service, not product) | `Service` + `Offer` | `Organization` |
| FAQ page (or section) | `FAQPage` | inherit `Article` if inside a post |
| How-to / tutorial | `HowTo` | `BreadcrumbList`, `VideoObject` (if video) |
| Recipe | `Recipe` | `Review`, `AggregateRating`, `VideoObject` |
| Local business / store-locator | `LocalBusiness` (or sub-type) | `Place`, `OpeningHoursSpecification`, `GeoCoordinates` |
| Homepage | `Organization` + `WebSite` | `WebSite` with `SearchAction` |
| About page | `Organization` (and/or `Person` if founder bio) | `BreadcrumbList` |
| Author bio page | `Person` | `Organization` (worksFor) |
| Event page | `Event` | `Place`, `Offer`, `Performer` |
| Video page | `VideoObject` | `Article` (if embedded in a post) |
| Job posting | `JobPosting` | `Organization`, `Place` |
| Course / lesson | `Course` | `Provider`, `CourseInstance` |
| Software product | `SoftwareApplication` | `Offer`, `AggregateRating` |
| Documentation | `TechArticle` | `BreadcrumbList`, `HowTo` |
| Comparison ("X vs Y") | `Article` | `FAQPage` (if FAQ), `BreadcrumbList` |
| Listicle ("Best X") | `Article` + `ItemList` | `BreadcrumbList`, `FAQPage` |
| Customer story / case study | `Article` | `Organization` (the customer), `Person` (quoted) |

## Local business sub-types

Use the most specific sub-type if it exists. A few common ones:
`Restaurant`, `Bakery`, `Hotel`, `LodgingBusiness`, `Dentist`, `MedicalClinic`, `LegalService`, `RealEstateAgent`, `AutoRepair`, `Plumber`, `Electrician`, `BeautySalon`, `HairSalon`, `GroceryStore`, `SportsClub`, `ChildCare`, `Library`, `Museum`, `MovieTheater`. If none fits, fall back to `LocalBusiness`.

## When to use `Article` vs `BlogPosting` vs `NewsArticle`

- `Article` - general purpose. Safe default.
- `BlogPosting` - informal, opinion, regular blog. Inherits from `Article`; either works.
- `NewsArticle` - time-sensitive news; expect Top Stories eligibility, but Google requires editorial standards (E-E-A-T, byline, publisher).

## When to *not* add `Review` / `AggregateRating`

Google requires the rated item to be the page's main content, not an embedded recommendation. If you write "I reviewed Product X and gave it 4/5", `Review` schema should mark up Product X - not your blog post. Misuse triggers manual actions.

## When to *not* add `FAQPage`

If your "FAQ" section is generic policy boilerplate or hidden behind tabs/accordions on a transactional page that isn't actually a Q&A page, Google will demote it. FAQ schema is for genuine question-answer content visible to the user.

## Universal additions

- **`BreadcrumbList`** - almost always include on pages below the homepage. Cheap and helpful.
- **`Organization`** - include on the homepage or in the global `<head>` so it's known site-wide. Use the same `@id` everywhere so search engines can connect them.
- **`WebSite`** with `SearchAction` - include on the homepage so Google can show a sitelinks search box.

## Combining with `@graph`

When you have 3+ blocks on a page, combine them under a single `@context` using `@graph`:

```json
{
 "@context": "https://schema.org",
 "@graph": [
 { "@type": "Organization", "@id": "https://example.com/#org", "name": "Acme", ... },
 { "@type": "WebSite", "@id": "https://example.com/#site", "publisher": { "@id": "https://example.com/#org" } },
 { "@type": "Article", "headline": "...", "author": { "@type": "Person", "name": "..." }, "publisher": { "@id": "https://example.com/#org" } }
 ]
}
```

The `@id` references let blocks point at each other without duplicating data.
