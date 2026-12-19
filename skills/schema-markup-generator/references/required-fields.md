# Required & Recommended Fields by Type

Required = page won't be eligible for rich results without it. Recommended = strongly improves chances. The `validate_schema.py` script enforces these.

## Article / BlogPosting / NewsArticle

**Required:**
- `headline` - ≤ 110 chars
- `author` - `Person` object with `name`
- `datePublished` - ISO 8601
- `image` - absolute URL; ≥ 1200×675

**Recommended:**
- `dateModified` - ISO 8601
- `publisher` - `Organization` object with `name` and `logo`
- `description` - short summary
- `mainEntityOfPage` - the canonical URL of the article

## Product

**Required:**
- `name`
- `image` - absolute URL

**Strongly recommended (for rich results):**
- `description`
- `brand` - `Brand` or `Organization` object
- `sku` (or `gtin`, `mpn`)
- `offers` - `Offer` or `AggregateOffer`

## Offer (used inside Product)

**Required:**
- `price` - number, no currency symbol
- `priceCurrency` - ISO 4217 (e.g., `"USD"`)
- `availability` - schema.org enum: `https://schema.org/InStock`, `OutOfStock`, `PreOrder`, `Discontinued`
- `url` - absolute URL of the product page

**Recommended:**
- `priceValidUntil` - ISO 8601 date
- `itemCondition` - `https://schema.org/NewCondition` (or `Used`, `Refurbished`)

## FAQPage

**Required:**
- `mainEntity` - array of `Question` objects

**Each Question requires:**
- `name` - the question text
- `acceptedAnswer` - `Answer` object with `text`

**Rules:**
- Only mark up Q&A actually visible on the page
- Don't include user-generated questions / forum content
- Each question should have one definitive answer (not multiple `acceptedAnswer` entries)

## HowTo

**Required:**
- `name`
- `step` - array of `HowToStep` objects, each with `text`

**Recommended:**
- `description`
- `image`
- `totalTime` - ISO 8601 duration (e.g., `"PT30M"`)
- `estimatedCost` - `MonetaryAmount`
- `supply` - `HowToSupply` array
- `tool` - `HowToTool` array

## Recipe

**Required:**
- `name`
- `image`
- `recipeIngredient` - array of strings
- `recipeInstructions` - array of `HowToStep` or strings

**Recommended:**
- `description`, `author`, `datePublished`
- `prepTime`, `cookTime`, `totalTime` - ISO 8601 durations
- `nutrition` - `NutritionInformation`
- `recipeYield`, `recipeCategory`, `recipeCuisine`
- `aggregateRating` (only if real ratings exist)

## Event

**Required:**
- `name`
- `startDate` - ISO 8601
- `location` - `Place` object with `name` and `address`

**Recommended:**
- `endDate`, `description`, `image`
- `offers` - for ticket info
- `performer`, `organizer`
- `eventStatus` - `EventScheduled`, `EventCancelled`, `EventPostponed`, etc.
- `eventAttendanceMode` - `OfflineEventAttendanceMode`, `OnlineEventAttendanceMode`, `MixedEventAttendanceMode`

## VideoObject

**Required:**
- `name`
- `description`
- `thumbnailUrl` - absolute URL
- `uploadDate` - ISO 8601

**Recommended:**
- `duration` - ISO 8601 duration
- `contentUrl` - direct video file URL
- `embedUrl` - embeddable player URL

## LocalBusiness (and sub-types)

**Required:**
- `name`
- `address` - `PostalAddress` object with `streetAddress`, `addressLocality`, `addressRegion`, `postalCode`, `addressCountry`
- `telephone`

**Strongly recommended:**
- `image`
- `url`
- `priceRange` - like `"$$"`, `"$"`, `"$$-$$$"`
- `openingHoursSpecification` - array of `OpeningHoursSpecification`
- `geo` - `GeoCoordinates` with `latitude` and `longitude`
- `sameAs` - array of profile URLs (Facebook, Yelp, etc.)

## Organization

**Required:**
- `name`
- `url`

**Recommended:**
- `logo` - absolute URL, square, ≥ 112×112
- `sameAs` - array of social profile URLs
- `contactPoint` - `ContactPoint` for support
- `address`

## Person

**Required:**
- `name`

**Recommended:**
- `url` - author bio page
- `image`
- `jobTitle`
- `sameAs` - LinkedIn, X profile URLs
- `worksFor` - `Organization`

## WebSite (homepage only)

**Required:**
- `name`
- `url`

**Recommended:**
- `potentialAction` with `SearchAction` - enables sitelinks search box

## BreadcrumbList

**Required:**
- `itemListElement` - array of `ListItem` with `position`, `name`, `item` (URL)

## JobPosting

**Required:**
- `title`
- `description`
- `datePosted` - ISO 8601
- `hiringOrganization` - `Organization`
- `jobLocation` - `Place` (or `applicantLocationRequirements` for remote)

**Strongly recommended:**
- `validThrough`
- `employmentType` - `FULL_TIME`, `PART_TIME`, `CONTRACTOR`, `TEMPORARY`, `INTERN`, `VOLUNTEER`, `PER_DIEM`, `OTHER`
- `baseSalary` - `MonetaryAmount` with `value` and `unitText`
