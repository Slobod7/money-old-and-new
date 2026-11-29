# Money, Old and New: website

The site for the Sunday letter. It's plain HTML and CSS built with Jekyll, which GitHub Pages runs for you, so there's nothing to install. The newsletter itself lives on Substack; every Subscribe button on the site points there.

**How the two fit together**

- **The site (your domain)** holds the in-depth articles, so search traffic builds on your own address.
- **Substack** sends the Sunday letter: a macro deep dive, a review or an opinion piece in rotation, with a link to the new article.

---

## Before launch: fill in your details

Open `_config.yml` and change every line marked `CHANGE ME`:

| Setting | What to put |
|---|---|
| `url` and `baseurl` | Already set to `https://moneyoldandnew.com` and `""`. If the domain ever changes, update `url` and the `CNAME` file together |
| `substack_url` | Your Substack address, for example `https://moneyoldandnew.substack.com` (later `https://letter.moneyoldandnew.com`). While it still says `YOUR-NAME`, every Subscribe button is replaced by "Signup isn't open yet", so nobody is sent to a dead page |
| `author.photo` | Path to your portrait, for example `/assets/img/bogdan.jpg`. Upload the photo to `assets/img/` first. It appears beside the About page introduction. Use a 4:5 portrait, at least 800px wide |
| `cloudflare_analytics_token` | Optional. Your Cloudflare Web Analytics site token (see "Analytics" below). Left empty, no analytics script loads and the privacy page says there are no analytics |
| `author.avatar` | A square photo cropped close to your face, at least 320px, for the circle in "Who writes it" on the home page. Left empty, the home page uses `author.photo` |

---

## Put it on GitHub Pages

1. Create a free GitHub account if you don't have one.
2. Create a **public** repository, for example `money-old-and-new`. Free Pages hosting needs a public repository, so anyone can read the files. Keep unpublished drafts in Notion, not here.
3. Upload everything in this folder: **Add file → Upload files**, drag the folder's contents in, then **Commit changes**.
4. Go to **Settings → Pages**. Under **Build and deployment**, choose **Deploy from a branch**, branch `main`, folder `/ (root)`, and save.
5. After a minute or two the site is live at `https://YOUR-USERNAME.github.io/money-old-and-new/`.

> On that temporary address, links will break until you connect your domain, because the site expects to live at the root of a domain. If you want to preview it there first, set `baseurl: "/money-old-and-new"` in `_config.yml`, then set it back to `""` when you add the domain.

## Connect your domain

The site is served at `moneyoldandnew.com`. The domain is registered at Cloudflare, and its DNS (Cloudflare → **DNS → Records**) holds these records, all set to **DNS only** (grey cloud), so GitHub can issue the HTTPS certificate:

| Type | Name | Value |
|---|---|---|
| A | @ | 185.199.108.153 |
| A | @ | 185.199.109.153 |
| A | @ | 185.199.110.153 |
| A | @ | 185.199.111.153 |
| AAAA | @ | 2606:50c0:8000::153 |
| AAAA | @ | 2606:50c0:8001::153 |
| AAAA | @ | 2606:50c0:8002::153 |
| AAAA | @ | 2606:50c0:8003::153 |
| CNAME | www | slobod7.github.io |

The `CNAME` file in this folder tells GitHub Pages which domain to serve; **Settings → Pages → Custom domain** shows the same name, with **Enforce HTTPS** ticked. Don't delete the `CNAME` file, or the site falls back to the github.io address.

Also verify the domain in your GitHub account (**Settings → Pages → Add a domain**), so nobody else can point a GitHub site at it.

## Connect Substack

1. Create the publication on Substack and copy its address into `substack_url`.
2. To use your own subdomain (for example `letter.moneyoldandnew.com`), go to Substack's **Settings → Domain**. Substack charges a one-time fee and shows the exact DNS record to add. At the time of writing, that's a CNAME for `letter` pointing to `target.substack-custom-domains.com`.
3. In Substack's theme settings, set the accent colour to `#173C32` (the site's forest green) so the signup page matches the site.
4. Every Subscribe button on the site goes to `substack_url/subscribe`, Substack's own signup page. The site never collects email addresses itself.

## Analytics

The site is set up for Cloudflare Web Analytics, and it's off until you add a token. Because the domain's DNS records are **DNS only**, Cloudflare can't add the script by itself, so the site does it.

1. In the Cloudflare dashboard, open **Web Analytics**, choose **Add a site** and enter `moneyoldandnew.com`.
2. Under **Manage site**, copy the token from the JS snippet into `cloudflare_analytics_token` in `_config.yml`. Check that the snippet still matches the one in `_layouts/default.html`.
3. Check the site isn't set to exclude EU visitors, or most of your readers won't be counted.
4. Push, open the site, and check that visits appear in the dashboard after a few minutes.

`privacy.md` changes by itself with the token: without one it says there are no analytics; with one it describes Cloudflare's script, with links to what Cloudflare says about it. Check that wording again if Cloudflare changes its terms, and bump "Last updated" when you change the page.

## Google Search Console

Add your domain in Search Console and verify it with the DNS record it gives you. Then submit `https://YOUR-DOMAIN/sitemap.xml`. The sitemap, RSS feed (`/feed.xml`) and `robots.txt` are generated automatically.

## Bing and the other search engines (IndexNow)

Bing's index also feeds DuckDuckGo's, Yahoo's and Ecosia's results, and Microsoft's Copilot, so it's worth as much care as Google.

1. **Bing Webmaster Tools.** Sign in at [bing.com/webmasters](https://www.bing.com/webmasters) and choose **Import from Google Search Console**. It brings the verified domain and the sitemap across, so there's nothing to verify again. Its AI Performance report shows which pages Copilot cites, and for which searches.
2. **IndexNow** tells Bing and the other search engines that take part (Yandex, Seznam, Naver, Yep and a few more; not Google) when a page is new, changed or gone. `.github/workflows/indexnow.yml` runs `scripts/submit-indexnow.py` every three hours. It reads the live sitemap, compares it with what it sent last time, and sends the difference. A data page counts as changed when its data does, because its date in the sitemap follows the data. A new article also sends the home page and the Articles page. The first run sends every page once.
   - **The key** is the file `a11f69604f3e48681b6dded293950c9d.txt` at the root of the repository: it's named after the key and holds the key, and the search engines fetch it to check the pages are yours. It's public by design. Don't rename, edit or delete it. To change the key, replace it with one new file whose name and contents match; there must be only one.
   - **What was sent** is kept in GitHub's Actions cache between runs, not in the repository. If the cache is lost, the next run sends every page again, which does no harm.
   - **To see what it would send** without sending anything: Actions → Tell search engines what changed → Run workflow, with "Only show what it would send" ticked. On your own computer: `python3 scripts/submit-indexnow.py --state .indexnow-state.json --dry-run`.
   - **A failed run needs you**, and its log says why: IndexNow refused the key or the addresses, the key file is missing or wrong, or the sitemap looks broken. A passing problem (no connection, IndexNow busy) only shows a warning and is tried again on the next run. The run fails if it has gone on for a day.
   - Tests: `python3 -m unittest tests/test_indexnow.py`.
3. **Brave** runs its own index and has no webmaster tools. It won't crawl what Googlebot can't, so nothing here needs changing. You can ask it to crawl a page at [search.brave.com/submit-url](https://search.brave.com/submit-url).

## Structured data (schema markup)

Every page carries schema.org markup (JSON-LD) that tells search engines what the page is and who wrote it. You don't write it: `_includes/schema.html` builds it from `_config.yml` and each page's front matter.

| Page | What it says |
|---|---|
| Every page | The site (WebSite) and you (Person: name, photo, topics, LinkedIn, X and Substack). There's no job title or employer, so it matches the bio readers see |
| An article | The article (BlogPosting: title, description, image, published and updated dates, author, word count), its breadcrumb (Home › Articles › the article), and its questions (FAQPage) when it has `faq`, and the review (Review: what you reviewed, your verdict and its score) when it has `review` |
| Home | Its common questions (FAQPage), from `faq` in `index.html`'s front matter |
| About | Your profile (ProfilePage) |
| Articles | The list of articles (CollectionPage) |
| A page under `/data/` | Its breadcrumb (Home › Data › the page). A page that shows a data series, not a calculator, also describes it (Dataset: name, period, place, what it measures, the source series), from `dataset_schema` in its front matter, so it can appear in Google Dataset Search. Give a new data page one too |

To check a page once it's live, paste its address into Google's Rich Results Test (search.google.com/test/rich-results) or the Schema Markup Validator (validator.schema.org). Search Console's **Enhancements** section reports any errors it finds as Google crawls the site.

Google stopped showing FAQ results on 7 May 2026, for every site, so the questions won't add a dropdown under your result in Google. The markup is standard schema.org and does no harm. Whether other search engines or AI assistants use it isn't documented. Mark up each question once: if an article repeats a question from the home page, leave it out of the article's `faq`.

---

## Design system

Quiet and well made: warm white pages, one forest green for the identity (the mark, the headline, the buttons, the signup blocks, the data in charts), and a deep cordial red as the third colour, the accent. The accent is the editor's red pen: the line across the top of every page, the small label that names a list (Latest articles, Common questions, an article's contents), the series name beside an article, the underline of a link, the underline of the current page and tab, the first letter of an article, and the editor's notes on a chart (marked events, shaded episodes, the money put in). It never colours running text, a button, a large surface or a data series, and a screen should show only a little of it. The filled surfaces are the forest blocks (on the home page, the Sunday letter, with white cards, and the closing signup; on the Data page, the same block as the Sunday letter) and the pale sage block that opens the home page, with a coin drawn at its left and blocks at its right (`_includes/hero-art.html`); on phones the block's bottom edge cuts the drawings off, so the first headline stays near the top. Article covers use the same pale sage ground. No gradients, shadows or textures. The full rules sit at the top of `assets/css/site.css`.

- **Type:** Besley regular for headings, articles and introductions; Besley for buttons too; Archivo for navigation, dates and bylines. Articles are set at 19px (18px on phones) with a 680px reading column.
- **Grid:** on wide screens a narrow left rail holds small labels, dates and an article's contents; everything else lines up on one column to its right. Below 960px the rail stacks above.
- **Colours:** text `#242824`, secondary text `#626960`, forest `#173C32`, the accent `#8A2022` (a leathery cherry red, deliberately not a pinkish burgundy), background `#FAF9F6`, dividers `#DEDFD7`, pale sage `#E6EDE8` (the opening block and the ground of every drawing). On forest, the accent is too dark to see, so its light sibling `#F0A8A6` stands in, for the section label and one small mark per block. The strip behind the home calculator's inputs is `#F0F0EA`. Dividers are decorative only; never put forest text on the accent or the reverse. To try a different accent, change `--accent` (and `--accent-soft`) at the top of `assets/css/site.css`: everything follows. One more colour appears in a single place: the fuel map shades rising prices in a clay brown (`#BD7138`, `#7A3D12`), because a change needs two opposed hues and the accent never colours data.
- **Masthead:** the gateway mark and the site name (set in Besley) at the left, Articles, Data, About and Subscribe at the right. At 640px and below the mark and the name get a little smaller and stay together, and the four links drop to a row of their own once they no longer fit beside them.
- **Home page:** top to bottom, the slogan "Macro, through your wallet" with the Subscribe button and the writer's name, on the pale sage block; the Latest articles list (the three newest, each with its cover, hidden until the first article is published), the Sunday letter block (forest, with its illustration in `_includes/illustration-sunday-letter.svg` and three cards), the old-vs-new calculator in compartments (inputs on a tinted strip, the answer as one sentence with the amount the red marks stand for picked out and repeated in both keys, the ranking and the chart as two framed cards, the rules, the yearly-rate note and the start-month suggestions folded into "How it works" under the chart), the other charts and calculators as a plain list (every card in `_data/data_pages.yml` except the euro inflation calculator, which the one above links to), who writes it (your photo, or your initials until `author.photo` is set), the common questions, and a closing Subscribe block in forest. The footer then opens with "Sources and notes": the calculator's disclaimer and sources, and the date the questions were checked. The header has no divider line on any page.
- **Headings and small print:** a heading stands alone, with no small label above it; the small accent label is kept only where it is the heading itself. A chart or calculator carries no disclaimer or source line of its own: those print in the page footer under "Sources and notes" (see "Small print in the footer" below).

### Known limitation: the wordmark

`assets/brand/wordmark.svg` is the approved live-type approximation. Its lettering is set in Georgia inside the SVG, so it depends on the fonts installed on the reader's device: Georgia on macOS, iOS and Windows, a similar serif elsewhere (most Android and Linux devices). It isn't final outlined artwork. The site doesn't currently use it: the header sets the name as text in Besley, which is hosted with the site and looks the same everywhere. When the final lettering is chosen, replace the file with an outlined version and swap it into `_includes/header.html`.

---

## Publish a new article

1. In the repository, open the `_posts` folder and click **Add file → Create new file**.
2. Name it `YYYY-MM-DD-short-address.html`, for example `2026-11-07-what-is-pump-fun.html`. The part after the date becomes the page address: `/articles/what-is-pump-fun/`. Don't change it after publishing.
3. Start the file with this block, then write the article below it:

```
---
title: "What is Pump.fun and how does it work?"
description: "One sentence that says what the reader gets, in 155 characters or fewer."
dek: "Optional: the line under the headline, if it should say more than the description."
seo_title: "Optional: the page's title in search results"
date: 2026-11-07 09:00:00 +0200
read_time: 8
topic: The Long View
image: /assets/img/guides/what-is-pump-fun/cover.jpg
cover: what-is-pump-fun
toc:
  - id: how-it-works
    label: How it works
  - id: risks
    label: The risks
faq:
  - question: "Can I lose money on Pump.fun?"
    answer: "Yes. Most tokens launched there go to zero. Answers can use **Markdown** and [links](https://example.com)."
  - question: "Is Pump.fun legal in the EU?"
    answer: "One or two short paragraphs."
---
```

Give every article its own `image`: it's the picture when the article is shared. Without one, it shares the default picture, `assets/img/og-default.png`, as a large card.

`cover` is the article's drawing on the site itself: beside its headline, and wherever the article is listed (the home page, Articles, "Read next"). It names a file in `_includes/covers/`, without the `.svg`. Leave it out and the article gets `covers/default.svg` (a coin, the gateway and blocks). To add one, copy an existing cover and redraw it inside the same `480 × 300` frame, using only the classes listed under "Drawings" in `assets/css/site.css` (`ink`, `solid`, `paper`, `t1` to `t3`, `mark` and so on), so it follows the palette, with the accent used for one mark. Keep it to the few things that tell the story, in the middle of the frame: in a phone's lists it is shown 120px wide, beside the summary and after the headline. Covers are decorative and hidden from screen readers; they're not the shared picture, which is still `image`.

`description` is what search results and the article lists show, so keep it to 155 characters or fewer. `dek` is optional: it replaces `description` under the headline only. `seo_title` is also optional: it's the page's whole `<title>`, with nothing added, so keep it to about 60 characters. Without one, the title is the article's `title`, then a bar and the site's name. Shared links always use `title`.

`faq` is optional. Its questions appear at the end of the article under "Common questions" (change the heading with `faq_heading: "Your heading"`), with a link in the contents, and search engines get them as FAQ markup. Write questions people actually search for, and answer each one in its first sentence.

For a review, add a `review` block to the front matter. It puts a verdict box at the top of the piece (the verdict, its score, and what you reviewed) and gives search engines Review markup, which can show stars under your result:

```
review:
  verdict: Read it           # books: Read it / Skim it / Skip it. Tools and products: Use it / Try it / Skip it
  summary: "The verdict in one sentence."
  type: Book                 # Book, SoftwareApplication (apps and tools) or Product (accounts, cards, devices)
  name: "The Price of Time: The Real Story of Interest"
  by: Edward Chancellor      # the book's author, or the company behind the tool or product
  year: 2022                 # optional
  isbn: "978XXXXXXXXXX"      # optional, books only: the 13-digit ISBN of the edition you read
  url: https://example.com   # optional: the official page for the book, tool or product
  disclosure: "I bought this book myself. Links to it are not affiliate links."   # optional, shown under the verdict
```

The score comes from the verdict: Read it and Use it score 3 out of 3, Skim it and Try it 2, Skip it 1. The scores are under `review_scores` in `_config.yml`. To score one review differently, add `rating: 2` to its `review` block. Don't use `review` for a bank, broker or exchange as a company: Google ignores editorial ratings of organizations. Review a specific account or card as a `Product` instead.

Every article shows "Published" and its `date`. When you change one, add `last_modified_at: 2026-12-06` under `date`. The page then also shows "Updated 6 December 2026", and the sitemap, the feed and the structured data say it changed. jekyll-sitemap and jekyll-feed read only that field, so don't use another name. Leave `date` as it was.

Any article whose text mentions Bitcoin, crypto or stablecoins, in either case, ends with "Disclosure: I write for Bitcoin.com and own some Bitcoin." `_layouts/post.html` prints it, unless the article already says "I write for Bitcoin.com". The layout doesn't reach the RSS feed or Substack, so an article relying on the automatic line goes out without it there: add the line to the Sunday letter yourself. It also looks for those three words only, so a piece that only says "Ethereum" or "blockchain" needs its own line.

To correct an error, set `last_modified_at` and add `changed: "Corrected 6 December 2026: the deposit rate was 2.25%, not 2.50%."`. That line shows under the dateline. The "How I work" page promises readers that changes are noted on the article, so don't skip it for a correction.

4. Commit. The article is live within a minute or two, appears first in the Latest articles list on the home page, and goes into the RSS feed. The list shows its title, date and `description`.
5. Write the Sunday letter on Substack and link to the article.

To schedule a post, commit it with a future `date`. `future: false` in `_config.yml` keeps it off the site until a build after that date (GitHub Pages' own default is `future: true`, which would publish it straight away). `.github/workflows/sunday-rebuild.yml` asks Pages to rebuild every Sunday at 08:15 UTC, so date a Sunday post before then: 09:00 in Bucharest is 07:00 UTC in winter and 06:00 UTC in summer. GitHub can run scheduled workflows late, so check the post is up. For any other day, push something after the post's date or use **Actions → Sunday rebuild → Run workflow**. The file itself is public in the repository from the moment you push it, whatever its date.

### Building blocks you can paste into an article

Section heading (the `id` must match an entry in `toc`):

```html
<h2 id="how-it-works">How it works</h2>
<p>Your paragraph.</p>
```

The short-version box. Keep `id="short"`: the page then lists "The short version" first in the article's contents, and adds one line after the box that offers the Sunday letter (a link, not a button; it shows only while signup is open):

```html
<section id="short" class="short-version" aria-labelledby="short-title">
<h2 id="short-title">The short version</h2>
<ul>
<li>First point: <strong>answer</strong></li>
</ul>
</section>
```

A ledger entry ("why it's here" and "the catch"):

```html
<div class="t-account">
<div class="t-why"><h4>Why it’s here</h4><p>…</p></div>
<div class="t-catch"><h4>The catch</h4><p>…</p></div>
</div>
```

An image with a source credit (put the file in `assets/img/guides/`):

```html
<figure class="figure">
<img src="{{ '/assets/img/guides/your-image.jpg' | relative_url }}" width="1400" height="700" alt="Describe what the image shows" loading="lazy">
<figcaption>What it shows. Source: example.com</figcaption>
</figure>
```

A table that turns into labelled blocks on phones (give every cell except the first a `data-label`):

```html
<div class="table-wrap" role="region" aria-label="What the table compares" tabindex="0">
<table class="data stack">
<thead><tr><th scope="col">Name</th><th scope="col">Best for</th></tr></thead>
<tbody>
<tr><th scope="row">Bitcoin</th><td data-label="Best for">Holding</td></tr>
</tbody>
</table>
</div>
```

Every article already ends with a subscription block, so avoid adding one early in the text. If you need one elsewhere, give it a unique `id`:

```liquid
{% include subscribe.html id="mid-title" heading="Get the next update when it lands" %}
```

For questions that open and close, use `faq` in the front matter (above) rather than writing the HTML by hand. Only the front matter version gets FAQ markup.

You can also write an article in Markdown (name the file `.md` instead of `.html`); the building blocks above still work inside it.

---

## Oil widgets

Two widgets for articles about oil: a chart of the Brent crude price, and a calculator that answers "if I had put money into oil from year X, what would I have today?". Paste either line into an article where you want it. Only pages with a widget load its script (`assets/js/oil-widgets.js`), and it reads its data from this site alone: no outside requests, cookies or storage, so the privacy page stays true.

### The Brent chart

```liquid
{% include oil-chart.html id="brent-since-1990" %}
```

- `id`: a name for this chart, different for each chart on the page. You can put several charts in one article.
- `title` (optional): a heading above the chart, for example `title="Brent since 1990"`.
- `range` (optional): the view it opens on: `1y`, `5y`, `10y`, `20y` or `all` (since 1990, the default).

Readers can switch the range and choose "Price at the time" or "In today’s dollars". Hovering, tapping or dragging shows the date and price; the chart can also be read with the keyboard (arrow keys, Page Up and Page Down for a year, Home and End). Under it, "Show the data" opens a table of yearly averages. Without JavaScript, the chart is a plain line of those yearly averages and the table still works.

The six annotations are set in `assets/js/oil-widgets.js` (`EVENTS`). Their prices and dates aren't typed in by hand: the update script finds them in EIA's daily data (`EVENTS` in `scripts/update-oil-data.py`) and writes them into the data file.

### The oil calculator

```liquid
{% include oil-calculator.html %}
```

- `title` (optional): replaces the heading "What if you had bought oil?".
- `id` (optional): only needed for a second calculator on the same page.

It starts at $1,000 in January 2000 (or $100 a month for monthly buying). Without JavaScript, it shows that case worked out in advance, with the rules and the note on what the spot price means.

### Where the data comes from

| Data | Source | Used for |
|---|---|---|
| Europe Brent spot price FOB, dollars a barrel | EIA series RBRTE: daily, monthly and yearly spreadsheets (no key needed) | Everything |
| US consumer prices | FRED series CPIAUCSL (seasonally adjusted) | "In today’s dollars" and the calculator’s inflation option in dollars |
| Euro area consumer prices | ECB Data Portal, HICP overall index, euro area, changing composition (`HICP.M.U2.N.000000.4D0.INX`, 2025 = 100) | The inflation option in euros |
| US dollars per euro | ECB reference rate (`EXR.D.USD.EUR.SP00.A`), from 4 January 1999 | The calculator in euros |

`scripts/update-oil-data.py` downloads these and writes two files:

- `assets/data/oil.json` (about 33 KB, 11 KB as sent): monthly rows since January 1990 (EIA’s average, the first trading day and its price, CPI, HICP and the euro rate that day), daily prices for the last two years, yearly averages, the annotation figures, and the dates the data runs to.
- `_data/brent_annual.json` (about 1 KB): the yearly averages, already formatted, for the table and the no-JavaScript chart, plus the calculator’s default case.

The script checks everything it downloads (the right series, dates in order, prices that make sense, nothing stale). If anything fails, it stops with an error and leaves both files as they were. If nothing changed, it rewrites nothing. "Updated" under each widget is the day the script last found new data.

**How these figures are defined** (agreed on 30 October 2026):

- Monthly and yearly averages are EIA’s own. The current month and year, which EIA hasn’t averaged yet, are the average of its daily prices so far, marked "so far".
- "First trading day" is the first day of the month with an EIA price. In 14 months since 1990, all before 2006, EIA’s daily series has no price until after the 4th (for example 11 May 1998), and the purchase happens on that first priced day.
- Euro purchases use the ECB rate for that day, or the ECB’s last rate before it on days it published none (mostly 1 May). The value today converts back at the rate for the date of the latest Brent price.
- "Today’s dollars" multiplies a price by the latest CPI over the CPI of its month; a yearly average uses the average CPI of the year’s months. Months after the latest CPI count as today’s money. US CPI for October 2025 was never published (the federal shutdown), so it’s taken as the geometric midpoint of September and November 2025 (324.654). The script fills only a single missing month like that one and stops on any longer gap.
- The calculator values your oil on the first trading day of each month and on the latest price’s date. Those points give the chart and the "Furthest behind" note under it. A yearly return is shown only after a year or more.

### How the data stays up to date

`.github/workflows/update-oil-data.yml` runs the script at 06:30 UTC on the 2nd and the 18th of each month (the 18th comes after the month’s US CPI), and commits the two files only if they changed. If a download fails, the run fails, GitHub emails you, and the site keeps the old data.

A push made with the workflow’s own token (`GITHUB_TOKEN`) does **not** start a GitHub Pages build. GitHub’s documentation says so in as many words ("Commits pushed by a GitHub Actions workflow that uses the GITHUB_TOKEN do not trigger a GitHub Pages build"). So after committing, the workflow asks Pages to rebuild through GitHub’s API, which its `pages: write` permission allows. This hasn’t run yet: after the first run, check **Actions** for a "pages build and deployment" run straight after "Update oil data". If it isn’t there, the fallback is a personal access token saved as a repository secret.

GitHub turns off scheduled workflows in a public repository after 60 days with no activity. If that happens, **Actions → Update oil data → Enable workflow** turns it back on.

### Update the data by hand

From this folder, with the Python that comes with macOS (nothing to install):

```bash
python3 scripts/update-oil-data.py
```

It prints what it wrote, or "No change". Then commit `assets/data/oil.json` and `_data/brent_annual.json`. You can also run the workflow from **Actions → Update oil data → Run workflow**.

### Check the calculator’s maths

Open `tests/oil-calculator.html` in a browser (double-click it). It runs the calculator on three cases worked out by hand from the raw EIA, ECB and FRED data (a lump sum in dollars, monthly buying in dollars and a lump sum in euros) and says "All 45 checks passed" or lists what failed. It uses `tests/oil-fixture.js`, a frozen copy of the data, so its answers don’t move when the data updates. Jekyll doesn’t publish `tests/` or `scripts/`.

### The fund example in the calculator’s note

The calculator’s note says funds that track oil futures earned far less than the spot price, and backs it up with one checked example (approved 30 October 2026):

> USO, a US fund that holds oil futures, shows the gap. From its launch on 10 April 2006 to the end of 2025, its value per share fell 87%. The spot price of WTI, the US crude it tracks, fell 16%.

The figures, all checked:

| | 10 April 2006 | 31 December 2025 | Change |
|---|---|---|---|
| USO net asset value per share | $67.39, or $539.12 after the 1-for-8 reverse split of 28 April 2020 | $69.10 | −87.2% ($1,000 → $128) |
| WTI spot, Cushing (EIA series RWTC) | $68.29 | $57.26 | −16.1% ($1,000 → $838) |
| Brent spot (EIA series RBRTE; no price on 10 April, so 6 April) | $67.58 | $61.35 | −9.2% |

Sources: USO’s annual reports on Form 10-K at SEC EDGAR. The [2006 report](https://www.sec.gov/Archives/edgar/data/1327068/000100371507000116/unitedstatesoilfundlp10k2006.htm) gives the starting net asset value ($67.39), the [2020 report](https://www.sec.gov/Archives/edgar/data/1327068/000110465921029202/uso-20201231x10k.htm) the reverse split, and the [2025 report](https://www.sec.gov/Archives/edgar/data/1327068/000110465926021501/uso-20251231x10k.htm) the year-end value ($69.10), adding that USO "has not previously made any cash distributions". So the change in value per share is the whole return. Spot prices come from EIA. Net asset value is used rather than the market price; the two were within 0.1% at the end of 2025 ($69.10 and $69.16). Most of the gap comes from rolling futures in contango: selling the expiring contract and buying a dearer later one. Interest on the fund’s cash and its fees also play a part. The comparison is with WTI because that’s what USO holds; Brent did a little better, but the gap is the same story.

These figures are fixed history, so the update script never changes them. To reword the example, edit the note in `_includes/oil-calculator.html`.

---

## ECB rates chart

Euro area inflation against the ECB's interest rates, month by month since January 2007, with each time the ECB raised rates into an energy shock shaded from its first hike to its first cut. Paste this line where you want it:

```liquid
{% include ecb-rates-chart.html id="ecb-rates" title="ECB rates and euro area inflation since 2007" %}
```

- `id`: a name for this chart, different for each chart on the page.
- `title` (optional): a heading above the chart.

It has two panels on one time scale: inflation (headline and core) on top, the ECB's main refinancing rate and deposit rate beneath, as step lines. A percentage point is the same height in both panels, so a rate and inflation can be compared across them. Jekyll draws the whole chart as inline SVG, so it reads the same without JavaScript, and "Show the data" opens a table of every month, newest first. `assets/js/ecb-chart.js`, loaded only by pages with the chart, adds a readout of the month's four figures on hover, tap or drag, and with the keyboard (arrow keys, Page Up and Page Down for a year, Home and End). It reads the figures from the chart's own table: no requests, cookies or storage.

Both rates are there because the ECB article quotes the main rate for 2008 and 2011 (4.25% and 1.50% at the peaks) and the deposit rate for 2022–26 (4.00% and 2.50%): the ECB steered with the first then and steers with the second now.

The existing `/data/ecb-interest-rates/` page adds a reading guide, linked primary sources and `_includes/ecb-rate-changes.html`. Its “Last changes shown” summary uses the chart's `steps` and compares each rate with its preceding distinct level, independently of the other rate. It shows effective dates, never inferred announcement dates; the opening step is labelled as a chart boundary when needed. This summary stays on the last changes in the saved history while the existing chart readout selects months. Both the summary and the guide render without JavaScript.

On that page, `content_updated` records the editorial review. The line under the introduction gives the two rates in force on the latest day of the ECB's daily series (`latest` and `rates_to` in the data file), so it can be more recent than the chart, which still ends at `hicp_to`. The "Observation dates" paragraph in the sources reads the same fields, so it moves with every update and nothing on the page is typed by hand. Until 13 November 2026 that paragraph recorded a manual check (2 November 2026: every stored monthly observation and effective-date step matched the five source series). The updater now makes the daily check on every run and refuses the update if it fails.

### Where the data comes from

| Data | ECB Data Portal series |
|---|---|
| Euro area inflation (HICP, all items), annual rate of change | `HICP.M.U2.N.000000.4D0.ANR` |
| Core inflation: HICP excluding energy, food, alcohol and tobacco | `HICP.M.U2.N.XEF000.4D0.ANR` |
| Deposit facility rate | `FM.B.U2.EUR.4F.KR.DFR.LEV` |
| Main refinancing rate: minimum bid rate of the variable rate tenders, 28 June 2000 to 14 October 2008 | `FM.B.U2.EUR.4F.KR.MRR_MBR.LEV` |
| Main refinancing rate: fixed rate, from 15 October 2008 | `FM.B.U2.EUR.4F.KR.MRR_FR.LEV` |

Inflation is Eurostat's, for the euro area in its changing composition: the same basis as the HICP index the oil calculator uses. The rate series list the day each change took effect, usually six days after the decision, and the step lines change on that day; the shading starts and ends on the day of the decision. The table gives the rates in force at the end of each month. The main rate is joined from its two series on 15 October 2008, when the ECB went back to fixed rate tenders.

The episodes are set in `EPISODES` at the top of `scripts/update-ecb-data.py`, as the dates of the decision on the first hike and on the first cut: 3 July to 8 October 2008, 7 April to 3 November 2011, 21 July 2022 to 6 June 2024, and 11 June 2026, still open.

### How it stays up to date

`scripts/update-ecb-data.py` downloads the five series and writes `_data/ecb_rates_inflation.json` (about 12 KB). It reuses the oil script's download and file helpers and keeps its rules. It checks everything: the right series, every month present, plausible values, inflation no more than four months old, the rate change dates up to date against the ECB's daily series, and each episode against the rates. If anything fails, it stops with an error and leaves the file as it was. If nothing changed, it rewrites nothing. The file also records the two rates in force on the latest day of the daily series (`latest`, `rates_to`), so a run on a later day normally rewrites it and moves its `updated` date, even when inflation has no new month.

When the ECB first cuts after 11 June 2026, the script stops and asks for the date of that decision. Add it as the end of the last entry in `EPISODES`, run the script again and commit.

The monthly workflow (**Actions → Update oil data**, on the 2nd and the 18th) runs it after the oil script. The run on the 2nd picks up the euro area's flash inflation estimate and any rate change that took effect after the 18th; until the 18th, the chart's latest month is that flash estimate. If one of the two fails, the other's update is still committed, and the run shows as failed so GitHub emails you. To update by hand, from this folder:

```bash
python3 scripts/update-ecb-data.py
```

It prints what it wrote, or "No change". Then commit `_data/ecb_rates_inflation.json`.

## Savings and mortgage rates page

`/data/savings-and-mortgage-rates/` (`data/savings-and-mortgage-rates.html`): what banks in each euro area country pay households on instant access, notice accounts and new term deposits, and charge on new mortgages, against the ECB's deposit rate and inflation. It has four euro area figures at the top, a chart since January 2003, a table of every country for the latest month, and a table of what banks passed on in each run of ECB rate rises. The chart can go into an article on its own:

```liquid
{% include bank-rates-chart.html id="bank-rates" %}
```

- `id`: a name for this chart, different for each chart on the page.
- `title` (optional): a heading above the chart.

Jekyll draws the chart as inline SVG, like the ECB chart, whose layout classes it shares. Four lines: new mortgages, new term deposits, the ECB's rate as a step, and instant access, each named in the key and, on screens wider than 600px, at its end (the end labels' heights come from the data file, pushed apart where two rates are close). Notice accounts and inflation are in the readout and the table. `assets/js/bank-rates.js` adds the readout on hover, tap and the arrow keys, reading the chart's own table, and lets the country table sort by any column. No requests, cookies or storage.

### Where the data comes from

| Data | ECB Data Portal series (`{area}`: `U2` for the euro area, or a member's code) |
|---|---|
| Instant access: overnight deposits from households, rate on all balances | `MIR.M.{area}.B.L21.A.R.A.2250.EUR.N` |
| Notice accounts: deposits redeemable at up to three months' notice, all balances | `MIR.M.{area}.B.L23.D.R.A.2250.EUR.N` |
| New term deposits: agreed maturity up to one year, new business | `MIR.M.{area}.B.L22.F.R.A.2250.EUR.N` |
| New mortgages: loans for house purchase, new business, all fixed periods | `MIR.M.{area}.B.A2C.A.R.A.2250.EUR.N` |
| ECB deposit rate, taken at each month-end | `FM.B.U2.EUR.4F.KR.DFR.LEV` |

Inflation is read from `_data/inflation_by_country.json`, so it matches the inflation by country page. The history starts in January 2003: the ECB marks earlier months as estimates. The ECB doesn't publish a notice-account rate for Greece, Portugal or Spain; those cells stay blank. The country table covers whichever members the ECB reports (21 in 2026, with Bulgaria). Romania and other EU countries outside the euro are not in these statistics.

A run of rate rises is found from the deposit rate at month-end: it starts in the month before the first rise and ends with the last month before a cut (or the latest month, while there hasn't been one). Each bank rate is measured from that first month to its highest in the run.

### How it stays up to date

`scripts/update-bank-rates-data.py` downloads the four series for every area and the ECB's rate, reads the inflation file, and writes `_data/bank_rates.json` (about 21 KB). It reuses the oil script's download and file helpers and keeps its rules: the right series, no gaps in the euro area history, plausible rates, at least 20 countries, the latest month no more than four months old, and inflation for that month present. If anything fails, it stops with an error and leaves the file as it was; if nothing changed, it rewrites nothing. Its tests are in `tests/test_bank_rates_updater.py`.

The workflow (**Actions → Update bank rates**) runs it on the 7th and the 14th of each month at 08:40 UTC: the ECB releases a month's figures about five weeks after it ends. To update by hand, from this folder:

```bash
python3 scripts/update-bank-rates-data.py
```

It prints what it wrote, or "No change". Then commit `_data/bank_rates.json`.

## Old-vs-new calculator

What euros put into cash at home, a bank deposit, German bonds, gold, US stocks, European stocks or Bitcoin would be worth today, as a lump sum or every month from any month since January 1999, in today's money or not. Paste this line where you want it:

```liquid
{% include old-new-calculator.html %}
```

- `id` (optional): needed only for a second calculator on the same page.
- `title` (optional): replaces the heading.
- `labelledby` (optional): the id of a heading outside the include that names the calculator. The include then drops its own heading.
- `interpretation` (optional): `true` adds the standalone euro page’s inflation answer, year/start tables, loss/recovery dates and extended source notes. Leave it unset for the homepage.
- `compact` (optional): `true` folds the rules into a "How it works" panel under the chart.

The home page uses it after the Sunday letter block, under its own heading and introduction: `{% include old-new-calculator.html id="home-old-new" labelledby="tool-title" compact=true %}`. The introduction's inflation figures (how far prices have risen since January 1999, and what €1,000 kept in a drawer since then buys now) come from `since` in `_data/old_new.json`, so they update with the data. The rest of its wording is fixed in `index.html`. The section and its introduction span the full page width.

It also has its own page at `/data/euro-inflation-calculator/` (`data/euro-inflation-calculator.html`), with the fuller method and sources, linked from the Data page, the footer and the home page.

### End month and share link

On `/data/euro-inflation-calculator/` the reader picks an end month as well as a start, and every result follows that window: the inflation answer, balances, returns, payment counts, falls, recoveries and all three tables. Real figures are in the end month's euros. The compact calculator on the home page keeps its fixed end at the latest month and its "today's money" wording. The switch is `include.interpretation` (`cc_dates` in the include), not a config setting.

**Link to this calculation** points back to the same page with a fragment: `view`, `amount`, `mode`, `start`, `end`, `real`, `asset`, `data`, plus `benchmark` for a gold-versus-stocks link. It saves inputs, never results, and its dates are explicit, so a later data release can't extend a saved window. `data` is the data file's update date: if it differs when the link is opened, a note says the figures can differ from what was first shown. `readPreset` treats every value as untrusted and refuses the whole link if any one doesn't match; months outside the stored history show an error, and dates are never moved to the nearest available month. Links made in the local gold-versus-stocks preview still open: without that view they show every asset for the same dates, with a note saying so.

There's no chart-image download. Tests: `node tests/euro-lookup-controls.cjs`.

### Typed amounts

The euro and Brent calculators read an amount typed the English way (1,000.50) or the continental way (1.000,50 or 1000,50). A comma or point before exactly three digits groups thousands; before one or two digits at the end it is the decimal mark; anything else (1,0000 or 1,000,50) is refused with the usual message instead of guessed. Until 13 November 2026 every comma was stripped, so 1000,50 was read as 100,050. A share link still carries a plain number and is read strictly. The rule is `parseAmount()` in `assets/js/old-new-calculator.js`, `assets/js/oil-widgets.js` and `assets/js/fuel-cost.js`, kept identical; `node tests/amount-input.cjs` checks all three.

### Standalone euro page interpretation

`data/euro-inflation-calculator.html` enables `interpretation=true`. The two `euro-inflation-*.html` includes hold its tables and explanatory content. All changing figures use the existing `assets/data/old-new.json`; no extra data refresh or new external browser requests are needed. January HICP observations (not annual averages) populate the €100 year table. The start comparison samples five-year starts, the selected start year and latest January. It uses a €100 lump sum and the common endpoint, marks unavailable assets, and labels unequal holding periods. Its final endpoint-price balances stay the same with the inflation toggle; its cumulative returns change.

Recovery means the first sampled month at or above the peak preceding the largest drawdown inside the selected window. It follows the underlying asset, excludes top-ups, and responds to the existing nominal/real toggle. No fixed-period best/worst-start claim is made.

Run `node tests/euro-inflation-content.cjs` for the new arithmetic, year conventions, availability and recovery cases. An optional second argument points to a pre-change calculator script for exact result regression checks. Build with `bundle exec jekyll build`; preview and check the existing `/data/euro-inflation-calculator/` route. The source-check date in the method include is editorial; the observation endpoint and data-update date continue to come from the usual updater. Costs and tax examples are hypothetical and do not alter the historical calculations.

### The home page's common questions

Ten questions near the end of the home page, in two columns ("The numbers" and "Your money"), that open and close. They come from `faq` in `index.html`'s front matter, each with a `column`. The same list feeds the FAQPage markup, so the page and the markup always match.

Some figures in the answers come from the calculator: each `[name]` in an answer, such as `[europe_2000]`, is replaced by `faq.name` in `_data/old_new.json`. The update script works those out with the calculator's data, so they move with it every month. To quote a new figure this way, add it to `faq` in `default_case()` in `scripts/update-old-new-data.py`. `_includes/faq-fill.html` does the replacing, for articles as well.

Every other figure is typed in with its month: the ECB's deposit rate, euro area, German and Romanian inflation, and the banks' deposit rates. Check them once a month, after the ECB's deposit-rate figures and the Eurostat inflation release, and change `faq_checked`, which the page shows as "Answers checked …".

The calculator lays itself out by its own width, not the screen's (a CSS container query on `.onc`). In an article column it's one column. From 860px wide, as on the home page from about 960px, the form runs in one row with every control level, and the chart sits beside the ranking and grows to the same height (on the home page it keeps its own height, with the folded rules under it).

It ranks the assets by what they'd be worth, each with a bar from €0, a tick for the money put in, its yearly return and its biggest fall. Choosing one shows its chart against the money put in, with a readout on hover, tap or drag, and with the keyboard (arrow keys, Page Up and Page Down for a year, Home and End). When the top asset is worth more than two and a half times the next, its bar is cut short with a notch, so the others stay readable. An asset with no figures for the chosen start (Bitcoin before July 2010, the bank deposit before January 2000) is listed beneath as not included. Without JavaScript, the include shows the default case (€1,000 at the end of January 2000, in today's money) as a table, worked out by the update script, with a line naming any asset whose figures start later (Bitcoin). `assets/js/old-new-calculator.js` is loaded only by pages with the calculator.

Its disclaimer carries the Bitcoin disclosure. Since 11 November 2026 the disclaimer and the source line print in the page footer, under "Sources and notes", not under the calculator (the author asked for the small print to move there). Keep the disclosure in that note.

**Small print in the footer.** Anything a page or include wraps in a pair of `<!--footnote-->` comments is lifted out of the page by `_layouts/default.html` and printed by `_includes/footer.html` under "Sources and notes", in the order it appeared. The calculators mark their disclaimers and source lines this way. Input hints, results and a chart's own caption stay where they are; so do the source lines under an article's charts. Write a footer note so it names its tool: it is read away from it.

**No small label above a heading.** A section, card or page title stands alone. The small accent label is kept only where it is the heading itself (Latest articles, Common questions, In this article, Read next).

### Where the data comes from

| Asset | Source |
|---|---|
| Bank deposit | ECB, households' deposits with agreed maturity of up to one year, new business: `MIR.M.U2.B.L22.F.R.A.2250.EUR.N`, compounded monthly |
| German bonds | ECB, Germany's 10-year yield: `IRS.M.DE.L.L40.CI.0000.EUR.N.Z`. Each month a new 10-year bond bought at par is valued at the next month's yield, then swapped for a new one |
| Gold | World Bank Pink Sheet, monthly average in dollars a troy ounce. The file's address changes with each release, so the script finds it through the link on the Commodity Markets page |
| US stocks, European stocks | Kenneth French's Data Library: market excess return plus the one-month T-bill rate, in dollars, dividends included |
| Bitcoin | Coin Metrics Community API, `PriceUSD`, daily, from July 2010 |
| Euros and inflation | ECB euro reference rates (the last of each month; gold uses the monthly average) and euro area HICP, as in the oil calculator |

Every value is at the end of its month, except gold's. Before launch, check the terms: Coin Metrics' Community data appears to be free for non-commercial use only (for anything else they ask you to contact info@coinmetrics.io), which matters if the site carries sponsored posts. Kenneth French's library and the World Bank's data ask for credit, which the source line gives.

### How it stays up to date

`scripts/update-old-new-data.py` writes `assets/data/old-new.json` (about 27 KB: each asset's value in euros at the end of every month since January 1999, and HICP) and `_data/old_new.json` (the default case for the page without JavaScript, and the figures the home page's questions quote). It reuses the oil script's download and file helpers and keeps its rules: if a download fails or looks wrong, it stops with an error and leaves both files as they were, and if nothing changed, it rewrites nothing. It runs to the latest month every source has; the deposit rate may lag by up to two months, carried forward from its latest month, and the page says so.

The monthly workflow runs it after the oil and ECB scripts. To update by hand, from this folder:

```bash
python3 scripts/update-old-new-data.py
```

Then commit `assets/data/old-new.json` and `_data/old_new.json`.

## Inflation break-even interest widget

Mounted beneath the historical calculator at `/data/euro-inflation-calculator/`. This is an independent, simplified one-year scenario using assumed future inflation, a custom tax on positive interest, and an optional balance fee (zero if blank). It does not read historical data, select a country’s tax rate, compare bank offers or make external requests. Defaults (2.5% inflation, 0% tax and 0% fee) are illustrative assumptions, not observed rates.

Embedding example, using the existing site stylesheet:

```liquid
{% include inflation-break-even.html id="article-break-even" title="What gross interest rate would keep up?" %}
```

Both parameters are optional. Use a unique `id` for each instance on the same page. The include loads `assets/js/inflation-break-even.js` once; each instance updates independently. Without JavaScript, it shows a labelled worked example and the model assumptions.

For decimal inflation `i > -1`, fee `0 <= f < 1` and tax `0 <= t < 1`, the exact non-negative threshold is `max(0, (((1+i)/(1-f))-1)/(1-t))`. Interest is credited once; tax reduces positive interest, then the fee applies to the whole remaining balance. At 100% tax, zero interest is sufficient only if deflation offsets the fee (`i + f <= 0`); otherwise no finite rate works. A 100% fee is always impossible within this model. Inflation at or below −100%, tax or fees outside 0–100%, non-finite values and malformed numbers are rejected. Dot and comma decimal separators are accepted; a blank fee means zero. There are no negative gross rates or tax refunds.

The UI rounds the threshold **up** to four decimal places and works out the after-tax/fee balance change and exact inflation-adjusted change from that displayed rate. The mathematical API also returns the unrounded threshold: 2.5% inflation, 33% assumed tax and no fee requires 3.7313432835820897%; the displayed sufficient rate is 3.7314%. This 33% test is a custom assumption, not a public Irish DIRT preset. The optional country-specific example is not implemented.

Run `node tests/inflation-break-even.js`, or open `tests/inflation-break-even.html` directly in a browser. Checks cover the acceptance example, independent end-balance calculations, deflation, fee ordering, tax/fee boundaries, invalid inputs and rounding. `tests/` stays excluded from Jekyll output.

Editorial check: 2 November 2026. The public source link supports the purchasing-power concept; the calculation follows the explicitly stated model. No historical observation date or live-rate badge applies to these user assumptions.

## Investment calculator with inflation

The formula-only scenario at `/data/investment-calculator-with-inflation/` models a starting amount, fixed nominal monthly payments, horizon, annual effective gross return, annual inflation and optional balance fee. These are assumptions, not market data; there is no feed or monthly update to run. The Data card is in `_data/data_pages.yml`. Canonical metadata and the Data breadcrumb use the existing Jekyll plugins and front matter; the sitemap is the site's own `sitemap.xml`.

Reuse the interface with `{% include investment-calculator.html %}`; pass a unique `id` for multiple copies and optional `labelledby` for an external heading. The include loads two scripts only on pages that use it. No requests, cookies or storage are added.

`assets/js/investment-math.js` is the reusable, DOM-free engine: `InvestmentMath.calculate({ startingAmount, monthlyContribution, months, annualReturn, annualInflation, annualFee })`. Amounts are numeric euros; months is a whole number; rates are annual effective decimals (0.05 means 5%). Pass `annualFee: 0` for no fee. `validate()` returns field errors, and `calculate()` rejects invalid inputs or unsupported result magnitudes. It returns monthly `points`, `final`, and the factors. A separate fee-comparison widget can call this engine with different fees without using this interface.

Each month's existing balance is multiplied by `((1 + annualReturn) * (1 - annualFee)) ** (1/12)`, then the payment is added. The no-fee path uses `(1 + annualReturn) ** (1/12)` on the same schedule. Real balances divide by `(1 + annualInflation) ** (month/12)`; real contributions sum each payment discounted from its own month. Real gains always use that contribution basis. Fee drag is the difference between the fee-free and fee-adjusted balance, including compounding, not a sum of bills.

`assets/js/investment-calculator.js` handles validation, the nominal chart and the yearly table. Editing inputs hides stale results until Calculate is selected; errors link to fields, and successful submissions focus the results heading. With JavaScript off, the method remains readable and the page explains that calculation needs JavaScript. On the page, the method opens with two summary paragraphs; its detail (growth and the fee, today's purchasing power, limits, sources) sits in expanders beneath them, and a card above it leads to the euro inflation calculator.

Check the engine with `node tests/investment-calculator.cjs` (no packages needed). Cases include zero rates/amounts/payments, zero/one/long horizons, negative rates, invalid values, effective-factor conversion, fee-free comparisons, payment timing and independent per-payment nominal/real accounting. The source/method date is in the new page's front matter and visible copy; update both when the method changes.

### Fee comparison

`_includes/fee-comparison.html` runs one scenario twice, changing only the annual balance fee, and shows both final balances, the difference, optional values in today's money, a chart and a yearly table. It sits on the investment calculator's page, under the calculator, with no page or data card of its own. To embed it in an article: `{% include fee-comparison.html id="article-fees" title="Your heading" %}` (give it a unique `id`). Its styles are in `site.css`.

The maths is `InvestmentMath.compareFees()` in `assets/js/investment-math.js`, which calls the calculator's own `calculate()` once per fee, so there's no second calculator. `assets/js/fee-comparison.js` only reads the form and draws, using the chart in `assets/js/investment-calculator.js`. The opening fee levels are example inputs, not typical fund charges, so don't describe them as typical. Tests: `node tests/fee-comparison.cjs`.

## Rate-change widget

`_includes/rate-change-impact.html`, on the ECB page, has two modes. **Savings** takes a balance, two annual effective rates and an optional tax assumption, and shows the interest over one year. **Loan** takes a remaining principal, remaining term and two nominal annual rates, and compares fixed-rate monthly payments. The reader enters their own bank's rates: nothing here assumes an ECB move reaches them. It can go in an article with `{% include rate-change-impact.html id="article-rates" %}`.

The maths is `savings()` and `loan()` in `assets/js/rate-scenarios.js`, which also runs the draft's mortgage widget (`_includes/mortgage-rate-impact.html`); `loan()` uses that widget's `payment()`. The opening figures are example inputs, not current rates. Tests: `node tests/rate-change.cjs` and `node tests/rate-scenarios.cjs`.

## Variable-rate mortgage chart

Horizontal bars: the share of new mortgages on a variable rate in each euro area country, most variable first, with the euro area beneath. Plain HTML and CSS, no script.

```liquid
{% include variable-mortgages-chart.html title="New mortgages on a variable rate" %}
```

- `title` (optional): a heading above the chart, set as a level-4 heading because the chart sits under an h3 in the ECB article.
- `id` (optional): only needed for a second copy on the same page.

The countries listed under `marked` in the data file (Finland and France, the two the ECB article contrasts) are drawn in forest with their names in bold; the rest are muted. "Show the data" opens a table with one decimal and the number of months behind each figure.

### Where the data comes from

ECB Data Portal series `RAI.M.{country}.SVLHPHH.EUR.MIR.Z`, one of the ECB's risk assessment indicators: new loans to households for house purchase with a floating rate or a rate fixed for up to one year, as a share of all new loans for house purchase. The ECB builds it from its MFI interest rate statistics (MIR); for the euro area it equals `MIR.M.U2.B.A2C.F.B.A.2250.EUR.N` divided by `MIR.M.U2.B.A2C.A.B.A.2250.EUR.N`. MIR publishes the split by rate fixation only for the euro area as a whole, which is why the country figures come from this indicator.

Each figure is the average of the monthly shares from October 2025 to September 2026. The ECB doesn't publish every month for Luxembourg (7 of the 12), Malta (9) and Greece (11), so those are averaged over the months it has, and Bulgaria's covers January to September 2026, since it joined the euro. The chart marks all four with an asterisk.

Averaged over 2021–24 in the same way, the series gives the European Parliament study's figures (ECTI, 2025): Finland and Lithuania 97%, Estonia 94%, the Netherlands 16%, Germany 12%, Belgium 7% and France 3%.

### Updating it

The data is fixed: `_data/variable_mortgages.json`, retrieved on 10 November 2026, and nothing updates it. To redo it, download every country at once from `https://data-api.ecb.europa.eu/service/data/RAI/M..SVLHPHH.EUR.MIR.Z?format=csvdata` (add `&startPeriod=` with a recent month if the full download times out), average each country's latest 12 months, and replace `rows` (most variable first), `euro_area`, `from`, `to` and `retrieved`. Round `share_rounded` from the unrounded average, but show a share below 100 as 99, not 100. The ECB revises past months, so a redo can move earlier figures by a few tenths.

---

## Fuel prices map

What a litre of petrol and diesel costs in each of the 27 EU countries this week, how much of it is tax, and where the price moved over four weeks. It lives at `/data/europe-fuel-prices/`. To put the map in an article, paste this line:

```liquid
{% include fuel-map.html id="fuel-prices" %}
```

One per page. Away from the fuel page it carries its own source line, ending with a link to the full page, and the fuel page then shows a card leading to the latest article that uses it.

The page has three parts driven by `assets/js/fuel-prices.js`, then a crude oil part of its own (see "Crude oil and the pump" below):

- **The map** (`_includes/fuel-map.html`), shaded by price or by four-week change, for petrol (Euro-super 95) or diesel, with a card beside it that splits one place's price into the part before tax and the tax. Without JavaScript it shows petrol prices, each country links to its row in the table, and the card shows the EU average.
- **Compare two countries**: the answer as a sentence, the figures side by side, and two years of weekly prices at the pump, before tax, or the tax alone. This part needs JavaScript.
- **The table**, cheapest petrol first. With JavaScript it shows one fuel at a time and sorts by any column; without, it shows both fuels side by side.

The fuel, the view and the two countries go into the page's address (`?fuel=diesel&view=change&country=fr&with=es`), so a comparison can be shared as a link. `country` and `with` take two-letter country codes; `with=eu` is the EU average.

Prices are kept as whole euros per 1,000 litres, which is a tenth of a cent a litre, and shown as €1.877. Tax is always the price with taxes minus the price without, from the same row of the bulletin, so the parts add up exactly. Changes are in cents with one decimal. The page types no figure by hand: its introduction, summary, card and table all read `_data/fuel_prices.json`.

One answer under "Questions about these prices" states a dated fact that the data can't supply: Spain's fuel duty cut of 1 October 2026. `content_checked` in the page's front matter is the day those answers were last checked. Update or remove that sentence when the cut ends.

### Where the data comes from

The European Commission's [Weekly Oil Bulletin](https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en), the workbook behind "Price developments 2005 onwards" (about 4.5 MB). Its sheets "Prices with taxes" and "Prices wo taxes" give each country's national average and the Commission's own consumption-weighted EU average, in euros per 1,000 litres, in rows dated by the Monday of each week. The first row names every column (`FR_price_with_tax_diesel`), and the script finds its columns by those names, not by position. Non-euro countries are already converted to euros by the Commission.

The workbook's own VAT and duty sheets are not used: they don't reproduce the gap between the two price sheets for every country (Ireland's and Poland's are well out), so the page shows total tax only.

The Commission allows reuse with credit and with changes indicated (its [legal notice](https://commission.europa.eu/legal-notice_en)). The page's sources say which steps are this site's.

### How it stays up to date

`scripts/update-fuel-data.py` downloads the workbook, reads it with Python's standard library, and writes `_data/fuel_prices.json` (about 13 KB: the latest week, ready-formatted, with each country's colour classes and the legends) and `assets/data/fuel.json` (about 56 KB: 105 weeks of the four series for each country and the EU). It checks the file as it goes: both sheets and every column present, the two sheets covering the same weeks, the latest week no more than 24 days old, every price plausible and above its pre-tax price, an EU average, and at least 24 of the 27 countries complete. If anything fails it stops with an error and leaves both files as they were. If nothing changed it rewrites nothing.

A country with no figure for the week is shown without one and named under the table. A country whose four figures repeat the week before exactly is marked with a dagger: the bulletin doesn't say whether prices held or no new figures arrived.

`.github/workflows/update-fuel-data.yml` runs it at 07:15 UTC on Mondays and Fridays and commits the two files only if they changed (**Actions → Update fuel data**, which you can also run by hand). The Commission publishes a week's prices a few days after its Monday; Friday's run normally finds them and Monday's catches a late bulletin. To update by hand, from this folder:

```bash
python3 scripts/update-fuel-data.py
```

It prints what it wrote, or "No change". Then commit `_data/fuel_prices.json` and `assets/data/fuel.json`. Give it a path to read a workbook you've already downloaded: `python3 scripts/update-fuel-data.py ~/Downloads/history.xlsx`.

If the Commission ever moves the workbook, the script fails with "Download failed". Copy the new link from the bulletin's page into `WORKBOOK_URL` at the top of the script.

### The map's outlines and colours

`_data/fuel_map.json` (about 21 KB) holds one SVG path per country and one for the land around them. The inflation map (`_includes/inflation-map.html`) draws from the same file, so a redrawn map changes both pages. `scripts/build-fuel-map.py` made it from Natural Earth's 1:50m countries, which are public domain. Nothing runs it on a schedule. To redraw the map, download [the GeoJSON file](https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson) and run `python3 scripts/build-fuel-map.py path/to/it`. Luxembourg and Malta carry a dot that keeps its size on any screen, because their outlines are too small to see or tap on a phone.

Prices are shaded light to dark in forest's hue, in five equal bands on round numbers that the script picks from the week's spread. The four-week change runs from forest (falling) through a neutral grey (within a cent) to a clay brown (rising). Both scales were checked for colour-blind readers. The colours are at the top of the fuel section in `assets/css/site.css`.

### Check the sums

```bash
python3 -m unittest tests/test_fuel_updater.py
node tests/fuel-prices.cjs
```

The first runs the script on a small workbook it makes itself: the latest week, the tax subtraction, a skipped week, a missing country, repeated figures, and the files it must refuse. The second checks that every figure the script printed for the page is the figure the page's JavaScript works out from the weekly history, then the comparison's sentences. Run both after changing either file.

### Crude oil and the pump

Three sections near the end of the fuel page set the price of petrol and diesel before tax against Brent crude, week by week since January 2005: a chart of the EU average, month by month; a table of every big swing in crude with what the EU's prices before tax did over the same weeks; and, for the swing still going, the same for each country. To put the chart in an article, paste:

```liquid
{% include fuel-crude-chart.html id="fuel-crude" %}
```

Away from the fuel page it carries its own source line, ending with a link to the full page, and the fuel page's "This data in an article" card then finds the article. `assets/js/fuel-crude.js` adds the chart's readout (each month's three prices and each fuel's gap to crude) and sorts the country table; without it, both read the same.

**How crude is matched.** Each bulletin week is matched with Brent's average over the seven days before its Monday: EIA's daily spot price in dollars a barrel (RBRTE), divided by the ECB's dollar rate that day (or the last before it) and by 158.987 litres a barrel. A week waits until EIA's prices reach the Friday before its Monday. Each month on the chart is the average of its bulletin weeks, so it won't match the Brent page's calendar-month figures; that is why the chart shows Brent in euros a litre only.

**How swings are found.** In the weekly figures, a high counts once Brent has fallen 25% below it, a low once it has risen 25% above it (`SWING` in the script). The series' first high or low is never a turn, since nothing shows how the price got there. The last swing runs from the last turn to the latest week, shown as running "to now". Each fuel's move is shown in cents and as a share of crude's; the share is left out when crude moved less than 5 cents (`SHARE_FROM`). Nothing is typed by hand: a new swing appears by itself once crude turns.

**What the page says about the gap.** Only what the sources support: the bulletin doesn’t split the price before tax, and EIA's pages on [diesel](https://www.eia.gov/energyexplained/diesel-fuel/factors-affecting-diesel-prices.php) and [petrol](https://www.eia.gov/energyexplained/gasoline/factors-affecting-gasoline-prices.php) prices name its parts (crude, refining, then distribution and retail, each with costs and profits). Neither says who keeps a widening gap, so the page doesn't either.

`scripts/update-fuel-crude-data.py` downloads the bulletin's workbook again, EIA's daily Brent and the ECB's daily dollar rate, and writes `_data/fuel_crude.json` (about 19 KB). It runs as its own step in the weekly fuel job, after the UK prices: if EIA or the ECB fails, the EU prices are still committed and the run then shows as failed. It refuses a stale bulletin, Brent more than two weeks behind it, a month with no matched week, fewer than 1,000 matched weeks, and implausible prices or rates, and leaves the file as it was. By hand, from this folder:

```bash
python3 scripts/update-fuel-crude-data.py
```

Then commit `_data/fuel_crude.json`. It takes a workbook path like the fuel script. To check it:

```bash
python3 -m unittest tests/test_fuel_crude_updater.py
```

It runs the script on a workbook and a Brent series it makes itself, with steps whose results can be worked out by hand, then checks the saved file against `assets/data/fuel.json`: every country's move in the last swing must be the same subtraction from the fuel page's own weekly history.

## Fuel cost calculator

What petrol or diesel costs for a drive in the UK or one EU country, or across several, at this week's average prices, in euros or pounds. It lives at `/data/fuel-cost-calculator/` (`data/fuel-cost-calculator.html`, `assets/js/fuel-cost.js`), with a card on the Data page and a link in the fuel page's introduction. It was built for the searches "fuel cost calculator", "petrol cost calculator" and "journey cost calculator", the largest the site has found in Ahrefs (28 November 2026).

The reader picks the fuel, the car's fuel use (litres per 100 km or UK mpg), kilometres or miles, one line per country with the distance driven in it (up to eight), a return journey, the number of people sharing the cost, and euros or pounds. The answer is one sentence, the litres, the cost, and the cost per 100 km, per mile or per person. With more than one country it adds a table by country and what all the litres would cost in the cheapest country on the route, with the caveat that a tank only carries so much.

Jekyll writes `_data/fuel_prices.json` (the EU) and `_data/uk_fuel_prices.json` (the UK) into the page's table of what 100 km costs, each row carrying its prices per 1,000 litres in its own money (`data-petrol`, `data-diesel`; the UK row is in pounds and marked `data-cur="gbp"`), with the pounds-to-the-euro rate on the table (`data-gbp-per-eur`). The script reads its prices from that table, so the weekly fuel update moves both pages at once and the calculator can't disagree with the table. The reader can show costs in euros or pounds; until they choose, a route through the UK shows pounds and any other euros, and the choice goes into a link only once they make it.

The UK file comes from `scripts/update-uk-fuel-data.py`, which the weekly fuel job runs after the EU update. It reads GOV.UK's description of the Department for Energy Security and Net Zero's [weekly road fuel prices](https://www.gov.uk/government/statistics/weekly-road-fuel-prices) to find the CSV of every week since 2018 (its address changes each week), takes the UK pump price of petrol and diesel for the EU figures' Monday (or the last week before it, at most 14 days back), and converts it at the ECB's euro reference rate for the pound (`EXR D.GBP.EUR.SP00.A`) for that day. Like the other updaters it stops with an error and leaves the file as it was if anything is missing or implausible, and rewrites nothing when nothing changed. If the UK figures fall more than two weeks behind the EU's, the page leaves the UK out rather than set it against another week. The prices are Crown copyright under the Open Government Licence v3.0, credited in the page's sources. Without JavaScript the form stays hidden and the page shows a worked example and the table at 6 litres per 100 km; `_includes/fuel-cost-money.html` does the cent rounding for those figures the same way the script does.

The choices go into the page's address (`#fuel=diesel&use=47.5&unit=mpg&dist=mi&route=fr-312.25_es-80&back=yes&people=4`), and "Copy a link to this drive" copies it. A link carries inputs, never prices, so it opens at the current week's. `readHash` refuses the whole link if any value is out of range or names a country with no row, and the calculator then shows its usual example with a note. A jump link to a section (`#fuel-cost-questions`) isn't read as a drive.

Switzerland and Norway are in neither source, so they can't be picked; one answer under the questions says so.

### Check the sums

```bash
node tests/fuel-cost.cjs
node tests/amount-input.cjs
python3 -m unittest tests/test_uk_fuel_updater.py
```

The first prices drives on this week's `_data/fuel_prices.json` and `_data/uk_fuel_prices.json`: every country's 100 km figure against what the Liquid include prints, mpg and miles, the way back, people, several countries and the cheapest one, pounds and euros both ways, the sentences, and share links, including the ones it must refuse. The second checks that the calculator reads typed numbers (`6,5`, `1.200`) the same way as the euro and Brent calculators. The third runs the UK updater on a small CSV made in the test, including the downloads it must refuse, and checks the committed UK file against the EU week.

## Inflation by country

The annual inflation rate of each of the 27 EU countries in the latest month on a map, split into food, energy, goods and services, where it is higher or lower than a year earlier, any country against the euro area (or another country) month by month since January 1999, and a table of all of them. It lives at `/data/inflation-by-country/` and is built the way the fuel prices page is, from the same parts. **The title and the address are provisional** until the search volumes have been checked in Ahrefs: to change the address later, change `permalink` in `data/inflation-by-country.html`, the card in `_data/data_pages.yml`, and the address in the three includes (the `<!--uses:…-->` comment and the links back), and add the old address to `redirect_from`.

The page is three includes. Each can go in an article on its own:

```liquid
{% include inflation-map.html %}
{% include inflation-country-chart.html id="romania-prices" country="RO" range="all" title="Romania against the euro area" %}
{% include inflation-ranking.html %}
```

- **The map** (`_includes/inflation-map.html`) shades each country by its annual inflation rate, with a card beside it for the euro area or the country chosen: the rate, core inflation, the rate a year earlier, the gap to the euro area, the highest rate on record and, under "By category", the four groups (a country's with the euro area's beside each, the one on the map in forest). Two sets of tabs: the measure (headline, core, food, energy, goods or services), and the rate or its change in a year. It uses the fuel map's outlines (`_data/fuel_map.json`) and its two colour scales: the price scale for the rate (higher is darker) and the diverging one for the change (forest for a rate that fell, clay for one that rose). One per page.
- **The comparison** (`_includes/inflation-country-chart.html`) sets one country against the euro area, or against another country: the latest month as one sentence, a small table (the month, the same month a year earlier, the change, the highest rate), then the two lines month by month, with every month in a table beneath: headline, then core, or the group chosen when it is one. Optional: `country` (a two-letter code; the default is whichever country has the highest rate that month, so the page opens on a different country as the ranking changes), `range` (`5y`, `10y`, the default, or `all`), `title`. Give each chart on a page its own `id`.
- **The table** (`_includes/inflation-ranking.html`) lists every country, highest rate first, with the euro area in its place in forest and bold; the six countries outside the euro carry an asterisk. For each measure: the rate, its change in a year and its gap to the euro area. Without JavaScript it shows headline and core side by side; the four groups' columns are in the page, hidden until a group is chosen. One per page: the map links each country to its row (`#inflation-ranking-RO`).

Away from the inflation page each carries its own source line, ending with a link to the page, and the page then shows a card leading to the latest article that uses one. On the page itself `source_in_method=true` leaves the source line to the page's sources.

Jekyll draws all three from `_data/inflation_by_country.json`, so the page reads the same without JavaScript: the map shaded by headline inflation with each country linking to its row, the card for the euro area, the comparison for its opening country against the euro area, and the table with headline and core side by side. `assets/js/inflation-by-country.js`, loaded only by pages with one of the includes, adds the tabs, a readout on the map on hover and focus, the choice of country (on the map, in the card, in the comparison or in the table: all of them follow), the second country to compare with, the chart's range and its readout on hover, tap or drag and with the keyboard (arrow keys, Page Up and Page Down for a year, Home and End), and a table that sorts by any column and shows one measure at a time. It reads `assets/data/inflation-by-country.json` from this site alone: no outside requests, cookies or storage. If that file is for another month than the page was built from, the script leaves the page as built.

The view goes into the page's address as a fragment (`#country=RO&with=DE&measure=core&view=change&range=all`), so it can be shared as a link. Only what differs from the view the page opens on is written. Every value is checked against the data, and one bad value refuses the whole fragment.

**The map's shades are set afresh at every update.** The rate has five equal bands on round numbers, the narrowest that hold that month's lowest and highest country (`rate_scale`: in September 2026, under 1.5% up to 6% or more). The change has a band for "within 0.2 points", then two bands each way, the outer one starting at 0.5, 1, 2, 5, 10 or 20 points, whichever is the largest that is still no more than half the biggest move (`change_scale`). The script writes the break points, each country's band and the legend's words to the data file; the page's JavaScript applies the same rules, and `tests/inflation-by-country.cjs` checks that the two agree for every country.

The page types no figure by hand. Its introduction, the line under it, the map's summary, the card, the comparison and the dated statements in its sources all read the data file. The answers under "Questions about these figures" state rules, not figures (what the HICP leaves out, why a falling rate is not falling prices, who the flash estimate covers, the ECB's 2% aim, how the euro area's rate is weighted, what core and the four groups contain). `content_checked` in the page's front matter is the day they were last checked.

### Where the data comes from

Eurostat's [prc_hicp_minr](https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_minr/default/table?lang=en), unit `RCH_A`: the HICP's annual rate of change, monthly, as Eurostat rounds it to one decimal. Six categories: `TOTAL` (all items), `TOT_X_NRG_FOOD` (all items excluding energy, food, alcohol and tobacco, "core") and the four main groups that make up all items, `FOOD` (food including alcohol and tobacco), `NRG` (energy), `IGD_NNRG` (non-energy industrial goods, "goods") and `SERV` (services). The names on the page and their order are `MEASURES` and `LABELS` at the top of the script. 28 areas: the euro area in its changing composition (`EA`) and the 27 countries. This is Eurostat's live dataset. `prc_hicp_manr` and `prc_hicp_midx` stopped at December 2025, when the HICP moved to a new classification, and the category dimension is now called `coicop18`.

The figures are Eurostat's own, not the ECB Data Portal's copy that the ECB rates chart reads. The two agree almost everywhere: at the 27 November 2026 update, 1 of 54,563 figures differed, by 0.1 point (on 14 November it was Greece, in 16 months of headline and of core; the ECB's copy has since caught up). A ranking should show the rate Eurostat publishes, so Eurostat is the source and the ECB's copy (`HICP.M.{area}.N.000000.4D0.ANR`, with `XEF000`, `FOOD00`, `NRGY00`, `IGXE00` and `SERV00` for the others, Greece as `GR`, the euro area as `U2`) is the check. For the euro area the two are identical, so this page and the ECB rates chart show the same line.

Headline inflation starts in January 1999 for every area. Core and the four groups start later: December 2000 for the euro area, and by December 2001 in every country. A month before a series starts is left empty, never estimated.

Eurostat flags some figures, and the script keeps the flags: estimates (France to December 2016, Malta 2006 to 2010) and, for core and the four groups in every area, "definition differs" up to December 2017 with breaks in January 2017 and January 2018. The page has one note for all five, so the script stops if a group's flags ever stop matching core's. The page lists them under "Estimates, breaks and checks", from the file. A flag the script doesn't know stops it.

Eurostat allows reuse with the source named (its [copyright notice](https://ec.europa.eu/eurostat/help/copyright-notice)). The ranking, the change over a year, the gap to the euro area and each country's highest rate are this site's work, and the page's sources say so. The map's outlines are Natural Earth's, which are public domain.

### How it stays up to date

`scripts/update-inflation-data.py` downloads the six categories from Eurostat and the ECB's copy of each, and writes `_data/inflation_by_country.json` (about 300 KB: each area's figures for the latest month in ranking order, the map's bands and legend, each chart's scales, the flags, and every month for every area) and `assets/data/inflation-by-country.json` (about 266 KB, 77 KB as sent compressed: the same months for the page's script). It reuses the oil script's download and file helpers and keeps its rules. It checks everything: the right dataset, unit and category; all 28 areas; every month present from each series' first; plausible values (wider ranges for the groups: energy can rise or fall far more than the total, `BOUNDS`); nothing more than four months old; core and each group starting by December 2001; and no figure more than 0.1 point from the ECB's copy, in no more than 1% of them. If anything fails it stops with an error and leaves both files as they were. If nothing changed it rewrites nothing.

**Both files end at the last month all 28 areas have.** Eurostat's flash estimate covers the euro area and its members only, so for about two weeks each month the six countries outside the euro hold the map and the table back a month, and the ECB rates page can show a later month for the euro area than this page does. That is deliberate: no country is set against another's earlier month.

`AREAS` at the top of the script lists the areas and says which use the euro. When a country adopts the euro, change its flag there. The script reads the member count from Eurostat's own label for the euro area ("EA21-2026") and stops if the two disagree.

The monthly workflow (**Actions → Update oil data**, on the 18th) runs it after the other three scripts. Eurostat publishes a month's full figures around the middle of the next month, sometimes after the 18th. When they come out after the workflow has run, the page keeps the earlier month until the next run: run the workflow by hand that week, or update from this folder:

```bash
python3 scripts/update-inflation-data.py
```

It prints what it wrote, or "No change". Then commit `_data/inflation_by_country.json` and `assets/data/inflation-by-country.json`.

### Check the sums

```bash
python3 -m unittest tests/test_inflation_updater.py
node tests/inflation-by-country.cjs
```

The first runs the script's checks on figures it makes itself: the common last month, a gap, a late start, a stale or wild figure, an unknown flag, the ECB comparison, the table's order and ties, the change over a year, the map's bands and legend, peaks, scales, and that a failed run leaves both files byte for byte as they were. The second checks that what the script worked out for Jekyll (each area's figures for both measures, its two shades on the map, the legend, each chart's scale, the sentences above the map and the comparison) is what the page's JavaScript works out from the monthly figures, then the address fragment. Run both after changing either file.

## Minimum wages in Europe

The gross monthly minimum wage in each of the 27 EU countries on Eurostat's latest date, in euros and by purchasing power, on a map, side by side for any two countries, and in a table of all of them. It lives at `/data/minimum-wage-europe/` and is built the way the fuel and inflation pages are, from the same parts.

The page is three includes. Each can go in an article on its own:

```liquid
{% include minimum-wage-map.html %}
{% include minimum-wage-compare.html %}
{% include minimum-wage-table.html %}
```

- **The map** (`_includes/minimum-wage-map.html`) shades each country by its minimum wage, with tabs for euros and purchasing power, and a card beside it for the EU or the country chosen: the amount, its rank, the other measure, the amount in the national currency where that isn't the euro, and the change in a year. The card for the EU gives how many countries have a national minimum wage, the highest and lowest in each measure and the five that have none. There is no EU average: Eurostat makes none. The five countries without a national minimum wage (Austria, Denmark, Finland, Italy and Sweden) are hatched, never shaded as zero. It uses the fuel map's outlines and its sequential scale. One per page.
- **The comparison** (`_includes/minimum-wage-compare.html`) sets two countries side by side: one sentence, a table of both measures and both ranks, a bar for each country in each measure (each scale runs from zero to the EU's highest in that measure, and the two are never set against each other), and every half-year either has a figure for. Jekyll draws Ireland against Germany (`DEFAULT_PAIR` in the script): Ireland is higher in euros and lower by purchasing power, which is the page's point. One per page.
- **The table** (`_includes/minimum-wage-table.html`) lists every country, highest in euros first, then the five without a national minimum wage by name. For each measure: the amount and its rank, and how many places a country moves between the two orders. Ranks are competition ranks: equal amounts share a rank, marked "=", and the next rank skips the shared places (Greece and Portugal are both 12= in euros in July 2026, and the next is 14). One per page: the map links each country to its row (`#minimum-wage-table-RO`).

Away from the minimum wage page each carries its own source line, ending with a link to the page. On the page itself `source_in_method=true` leaves the source line to the page's sources.

Jekyll draws all three from `_data/minimum_wage_europe.json`, so the page reads the same without JavaScript: the map in euros with each country linking to its row, the card for the EU, the comparison for Ireland and Germany, and the table with both measures. `assets/js/minimum-wage-europe.js`, loaded only by pages with one of the includes, adds the tabs, a readout on the map on hover and focus, the choice of country (on the map, in the card or in the table), the comparison's two countries, and a table that sorts by any column. The euros and purchasing power tabs also sort the table. It reads `assets/data/minimum-wage-europe.json` from this site alone. If that file is for another half-year than the page was built from, the script leaves the page as built.

The view goes into the address as a fragment (`#country=RO&with=DE&measure=pps`: Romania on the map and first in the comparison, against Germany, in purchasing power), so it can be shared as a link. Only what differs from the view the page opens on is written. Every value is checked against the data, and one bad value refuses the whole fragment.

**The map's shades are set afresh at every update**: five equal bands on round numbers, the narrowest that hold the lowest and highest country in each measure. A figure on a break joins the band above. The script writes the break points, each country's band and the legend's words to the data file. The page's JavaScript applies the same rules, and `tests/minimum-wage-europe.cjs` checks that the two agree.

The page types no Eurostat figure by hand. The Ireland and Spain section is the exception, and it is kept apart on purpose: see below.

### Where the data comes from

Eurostat's [earn_mw_cur](https://ec.europa.eu/eurostat/databrowser/view/earn_mw_cur/default/table?lang=en), half-yearly, in three units: `EUR` (euros), `PPS` (purchasing power standards) and `NAC` (the national currency, which for euro countries is the euro at its fixed rate). Eurostat dates each figure at 1 January (`S1`) or 1 July (`S2`) and publishes it about a month later.

- **The figures are Eurostat's own**, gross and monthly. The script never converts or adjusts them: no PPS made from price levels, no hourly rate from an assumed working week, no EU average.
- **Purchasing power** is Eurostat's figure in PPS: a common unit that adjusts for price differences between countries. It is not euros and not take-home pay, and the page says so wherever it shows one. Every PPS figure for 2026 is flagged as an estimate, and the page shows the flag.
- **No national minimum wage** is Eurostat's flag `m` ("data cannot exist"). The script expects exactly the five countries in `NO_NATIONAL` to have it and stops if the set changes, so a country that gains or drops a national rate gets a human look first.
- **The change in a year** is worked out in the national currency, so a move in the exchange rate isn't counted as a pay rise.
- `CONVERSIONS` at the top of the script says how Eurostat turns an hourly or weekly rate, or 14 payments a year, into its monthly figure, for the countries where it does (Germany, Ireland, France, the Netherlands, Malta, Greece, Spain and Portugal). The hours are the ones each country supplies to Eurostat, as Eurostat's [metadata](https://ec.europa.eu/eurostat/cache/metadata/en/earn_minw_esms.htm) gives them. `METHOD_CHECKED` is the day that was last checked.

Eurostat allows reuse with the source named (its [copyright notice](https://ec.europa.eu/eurostat/help/copyright-notice)). The ranks, the places moved, the change in a year and the map's bands are this site's work, and the page's sources say so.

**Ireland and Spain** set their minimum wage differently from the monthly figure Eurostat compares: Ireland by the hour, with lower rates under 20; Spain by the month, paid 14 times a year. The page explains both from the laws themselves, in `_data/minimum_wage_national.yml`, which is typed by hand and kept apart from Eurostat's figures. **Check it by its `review_by` date** (1 January 2027): Ireland's rate rises to €14.94 an hour on 1 January 2027 (S.I. No. 533/2026), and the page switches to it by itself on the first build after that date. Spain's 2026 decree runs to 31 December 2026, and its 2027 decree must be added by hand once it is published in the BOE. Once the `review_by` date has passed, the review-date check fails the monthly run (see "Review dates").

### How it stays up to date

`scripts/update-minimum-wage-data.py` downloads the three units for all 27 countries and writes `_data/minimum_wage_europe.json` (about 44 KB: each country's figures on the latest date in rank order, the card for the EU, the comparison for the opening pair, the map's bands and legend, and the flags) and `assets/data/minimum-wage-europe.json` (about 27 KB: every half-year since 1999 for the page's script). It reuses the oil script's download and file helpers and keeps its rules. It checks the dataset's layout, every flag (one it doesn't know stops it), the five countries without a rate, plausible amounts, no six-month change in the national currency below 0.7 times or above 1.5 times, no half-year skipped, at least 20 countries with a rate, and a latest date no more than ten months old. If anything fails it stops with an error and leaves both files as they were. If nothing changed it rewrites nothing.

- **Both files end at the latest half-year every country has.** When Eurostat publishes a new half-year for some countries first, the page stays at the earlier one and says which countries it is waiting for, so no country is set against another's earlier date.
- **Revisions**: each run compares Eurostat's figures with the saved ones, half-year by half-year, and records any it changed or withdrew in `revisions`. The page says how many there were at the last update.
- The page distinguishes three dates: the date the figures are for (1 July 2026), the day Eurostat last updated the dataset (`source_updated`) and the day this script last found new data (`updated`).

The monthly workflow (**Actions → Update oil data**, on the 18th) runs it after the inflation script. Eurostat publishes a new half-year around the end of January and of July, so the page normally moves in February and August. To update by hand from this folder:

```bash
python3 scripts/update-minimum-wage-data.py
```

It prints what it wrote, or "No change". Then commit `_data/minimum_wage_europe.json` and `assets/data/minimum-wage-europe.json`.

### Check the sums

```bash
python3 -m unittest tests/test_minimum_wage_updater.py
node tests/minimum-wage-europe.cjs
```

The first runs the script's checks on figures it makes itself: reading Eurostat's file, the latest complete half-year and the one still waiting, the five countries without a rate, a stale, wild or skipped figure, an unknown flag, ranks and ties, the map's bands and legend, the sentences, revisions, and that a failed run leaves both files byte for byte as they were. The second checks that what the script worked out for Jekyll (ranks, shades, legend, the sentences above the map and the comparison, the card for the EU, the comparison's rows and history) is what the page's JavaScript works out, then the card in each measure, a country with no rate and one with no figure, the table's orders and the address fragment. Run both after changing either file.

## Cheapest and most expensive countries in Europe

What the same shopping costs in 37 European countries against the EU average, for everything households buy and for twelve parts of it, on a map, side by side for any two countries, and in a table of all of them. It lives at `/data/cheapest-countries-in-europe/` and is built the way the fuel, inflation and minimum wage pages are, from the same parts, on a wider map.

The page is three includes. Each can go in an article on its own:

```liquid
{% include price-levels-map.html %}
{% include price-levels-compare.html %}
{% include price-levels-table.html %}
```

- **The map** (`_includes/price-levels-map.html`) shades each country by Eurostat's price level index (EU average = 100), with a select of what to compare: everything households buy, goods, services, or one of ten parts (food and soft drinks, alcoholic drinks, tobacco, clothes and shoes, housing and energy, household energy, transport, phones and internet, recreation and culture, restaurants and hotels). The card beside it shows Europe (the cheapest and the most expensive, in Europe and in the EU) or the country chosen: its index, how far it is from the EU average, its rank in Europe and in the EU, its level twenty years before, and its cheapest and dearest part. It uses the fuel page's diverging scale in fixed bands (under 70, 70 to 90, 90 to 110, 110 to 130, 130 or more), the same for every measure, so that one part can be set against another. One per page.
- **The comparison** (`_includes/price-levels-compare.html`) sets two countries side by side: one sentence for the measure chosen ("what costs €100 in Germany costs about €60 in Romania"), every measure in a table, and every year since 1995 of the whole. Jekyll draws Romania against Germany (`DEFAULT_PAIR` in the script). One per page.
- **The table** (`_includes/price-levels-table.html`) lists every country, cheapest first, with its index, its distance from the EU average and its rank in Europe and in the EU, for the measure chosen (either select changes both). Below it, folded away, every measure for every country in one table. One per page: the map links each country to its row (`#price-levels-table-RO`).

Away from the price levels page each carries its own source line, ending with a link to the page. On the page itself `source_in_method=true` leaves the source line to the page's sources.

Jekyll draws all three from `_data/price_levels_europe.json`, so the page reads the same without JavaScript: the map, the card for Europe, the comparison for Romania and Germany, the table for everything households buy, and every measure in the folded table. `assets/js/price-levels-europe.js`, loaded only by pages with one of the includes, adds the choice of measure, a readout on the map on hover and focus, the choice of country (on the map, in the card or in the table), the comparison's two countries, and a table that sorts. It reads `assets/data/price-levels-europe.json` from this site alone. If that file is for another year than the page was built from, the script leaves the page as built. The view goes into the address as a fragment (`#country=RO&with=DE&prices=food`), so it can be shared.

The page's common questions quote the cheapest and the dearest country and the year from the data: each `[pl_name]` in an answer is filled in by `_includes/faq-fill.html` from `faq` in the data file, on the page and in its FAQPage markup alike.

### Where the data comes from

Eurostat's [prc_ppp_ind_1](https://ec.europa.eu/eurostat/databrowser/view/prc_ppp_ind_1/default/table?lang=en), indicator `PLI_EU27_2020`, yearly, in the COICOP 2018 classification Eurostat brought in in December 2025.

- **"Everything" is household final consumption expenditure** (`E011`), the measure Eurostat's own comparisons of consumer prices use, from 1995. It is not actual individual consumption (`A01`), which adds what governments provide, such as health and schooling, and ranks the cheap end differently.
- **The parts start in 2022**, so only the whole has years. "Goods" and "Services" are `P0101` and `P0201`; the ten parts are `A` codes, listed with their page names in `MEASURES` at the top of the script.
- **The United Kingdom has only the whole.** Eurostat's comparison covered it until 2020; since then Eurostat shows the OECD's figures for it, for reference, and none for the parts. The page says "No figure" for it in each part.
- **Ranks are rough.** Eurostat's notes say price levels are not meant to establish a strict ranking; the page says so in its sources and its questions.
- Kosovo takes part in Eurostat's surveys but has no published figure. The United States and Japan are in the dataset for reference; the page leaves them out.

Eurostat publishes a first estimate of each year in June and recalculates the three years before in December ([its notes](https://ec.europa.eu/eurostat/cache/metadata/en/prc_ppp_esms.htm), read 29 November 2026). Eurostat allows reuse with the source named.

**The euro** (`EURO_SINCE` in the script) is typed by hand: the year each country's prices were first in euros, which decides whether the card adds a note that the exchange rate moves the figure. Bulgaria is in it from 2026, so its note goes once Eurostat's figures for 2026 arrive.

### How it stays up to date

`scripts/update-price-levels-data.py` downloads the thirteen measures for the 37 countries and the EU and writes `_data/price_levels_europe.json` (about 34 KB) and `assets/data/price-levels-europe.json` (about 14 KB). It reuses the oil script's download and file helpers and keeps its rules. It checks the dataset's layout, every flag (one it doesn't know stops it), that the EU is 100 in every measure, plausible figures, no move in a year below 0.7 times or above 1.45 times, no year skipped, at least 30 countries in every part, every country in the whole, and a latest year that isn't stale (from September, last year's figures must be in). If anything fails it stops with an error and leaves both files as they were. If nothing changed it rewrites nothing. A newer year that only some countries have is named in the data, not shown, and each run records what Eurostat revised.

The monthly workflow (**Actions → Update oil data**, on the 18th) runs it after the minimum wage script, so the page normally moves in late June or July and in December. To update by hand from this folder:

```bash
python3 scripts/update-price-levels-data.py
```

The map's outlines are `_data/europe_map.json`, drawn once by `python3 scripts/build-fuel-map.py --europe path/to/countries.geojson` from Natural Earth's 1:50m countries. The script's plain run still draws the EU-only `_data/fuel_map.json`, unchanged.

### Check the sums

```bash
python3 -m unittest tests/test_price_levels_updater.py
node tests/price-levels-europe.cjs
```

The first runs the script's checks on figures it makes itself: reading Eurostat's file, the latest complete year and one still waiting, a part with a country missing, stale, wild, implausible or skipped figures, an EU that isn't 100, ranks and ties, the shades, the sentences, the flags, revisions, and that a failed run leaves both files byte for byte as they were. The second checks that what the script worked out for Jekyll is what the page's JavaScript works out, then the cards, a country with no figure, ties, the table's orders and the address fragment.

## Add a data page

1. Put the page in `data/`, with `permalink: /data/your-page/` in its front matter. The nav and the breadcrumb pick it up from the address.
2. Add one entry to `_data/data_pages.yml`, with `title`, `description` and `url` (`label` is no longer shown). The Data page shows the cards in that order, and needs no HTML or CSS changes.
3. Open it the way the other data pages open, so they all read as one set. Wrap the page in `<div class="wrap calc-page">`, then:
   - a `<header class="page-head">` holding the title (`page-title`), a short introduction (`page-lede`) and one line saying how recent the figures are (`meta page-vintage`: the fact in bold, a middle dot, then the update date, both read from `_data/`);
   - `{% include page-jumps.html %}` straight after it. It draws the numbered jump links from the page's front matter: `jumps` (a list of `label` and `href`, in page order) and `sources_href` (the anchor of the page's sources, shown at the right as "Sources & method").
   - End the page with its sources, after any questions.
4. If the page shows data from a file in `_data/` that has an `updated` date, name that file in the page's front matter: `dataset: brent_annual` for `_data/brent_annual.json`. The page then counts as changed whenever its data is: `_includes/page-modified.html` gives the later of `last_modified_at` and the data's date to `sitemap.xml` and to the page's markup (`dateModified`), so the monthly update moves both without anyone editing the page. Change `last_modified_at` yourself only when you change the page.
5. To link the page and the articles that use its chart, both ways and with nothing listed by hand: have the chart's include print a comment naming the page before its figure (`<!--uses:/data/your-page/-->`), and end its source caption with a link to the page when it's shown anywhere else (see `_includes/oil-chart.html`). Then put `{% include data-articles.html %}` on the page: it shows a card leading to the latest article that contains that comment, and nothing while there is none.

6. If the page states a fact typed by hand that will go out of date (a tax, a law, a rate "since" a date, "this year"), add it to `_data/review_dates.yml` (see "Review dates").

`sitemap.xml` at the top of the site replaces the one the jekyll-sitemap plugin would write (the plugin steps aside when the file exists). It lists the same addresses; the only difference is the date rule above.

## Review dates

The updates refresh every figure that comes from a download. They can't refresh a fact typed by hand: a tax cut that ends, the ECB's rate "since 16 September", "its second rise this year". Each of those has an entry in `_data/review_dates.yml`: what the fact is, where it is, the date to check it by and how to check it.

`scripts/check-review-dates.py` lists them. It also reads the top-level `review_by` line of any other file in `_data/`, so `_data/minimum_wage_national.yml` counts without a second entry. The monthly workflow runs it as a job of its own, **Check the review dates**, on the 2nd and the 18th:

- Once a date has passed, the job fails and GitHub emails you. The run's page names the fact and points at its line.
- A date in the next 16 days shows on the run's page as coming up, without failing, so the run before a date always warns.
- The data job is separate, so a passed date never stops the data updating, and the email says which of the two failed.

When you've checked a fact, correct the page if it needs it, then move its `review_by` on to the next date to check it by. When the fact has gone from the site, delete its entry. To see what will be due on a later day, from this folder:

```bash
python3 scripts/check-review-dates.py --today 2027-01-02
```

The file keeps to a simple form, described at its top, so the script can read it without a YAML library: four lines an entry, each value in double quotes. The script stops with an error on anything else, and when the file or folder an entry names doesn't exist, so a mistake or a moved page fails the run instead of hiding an entry. `tests/test_review_dates.py` checks the script and that the site's own files read.

## Where things are

| File or folder | What it controls |
|---|---|
| `_config.yml` | Site name, your details, Substack address |
| `_config.preview.yml` | Local preview only: a stand-in Substack address so the Subscribe buttons show, the sample articles in `_drafts/` (images in `assets/img/samples/`, both ignored by git), and the gold-only view. GitHub Pages ignores this file |
| `index.html` | Home page |
| `articles/index.html` | The list of all articles |
| `_posts/` | The articles themselves |
| `about.html`, `how-i-work.md`, `subscribe.html`, `privacy.md`, `404.html` | The other pages |
| `data/` | The Data page (`index.html`) and a page for each chart and calculator, at `/data/…`. Their introductions read their figures from `_data/`, so they update with the charts. Keep typed figures out of them. Each moved page keeps its old address working with `redirect_from` in its front matter |
| `_data/data_pages.yml` | The cards on the Data page (see "Add a data page") |
| `_layouts/` | The page frames (article layout, default layout, simple page) |
| `_includes/` | Shared pieces: header, footer, the subscription block and the signup button |
| `assets/css/site.css` | All the styling. Colours, widths and fonts are at the top under `:root` |
| `assets/js/site.js` | Two small enhancements: the Copy link button and screen-reader roles for tables on phones. Pages work without it |
| `assets/js/oil-widgets.js` | The oil chart and calculator (see "Oil widgets"). Loaded only by pages that use them |
| `assets/data/oil.json`, `_data/brent_annual.json` | The oil widgets' data, written by `scripts/update-oil-data.py`. Don't edit by hand |
| `assets/js/ecb-chart.js` | The ECB chart's readout (see "ECB rates chart"). Loaded only by pages that use it; the chart works without it |
| `_data/ecb_rates_inflation.json` | The ECB chart's data, written by `scripts/update-ecb-data.py`. Don't edit by hand |
| `assets/js/old-new-calculator.js` | The old-vs-new calculator (see "Old-vs-new calculator"). Loaded only by pages that use it |
| `assets/data/old-new.json`, `_data/old_new.json` | The old-vs-new calculator's data, written by `scripts/update-old-new-data.py`. Don't edit by hand |
| `_data/variable_mortgages.json` | The variable-rate mortgage chart's data, fixed (see "Variable-rate mortgage chart") |
| `_includes/fuel-map.html`, `assets/js/fuel-prices.js` | The fuel prices map and the fuel page's comparison and table (see "Fuel prices map"). The script is loaded only by pages with the map |
| `_data/fuel_prices.json`, `assets/data/fuel.json` | The fuel page's data, written by `scripts/update-fuel-data.py`. Don't edit by hand |
| `_data/fuel_map.json` | The map's outlines, written once by `scripts/build-fuel-map.py` and shared by the fuel map and the inflation map. Don't edit by hand |
| `_data/europe_map.json` | The wider map's outlines (the EU and ten other European countries), written once by `scripts/build-fuel-map.py --europe` for the price levels map. Don't edit by hand |
| `_includes/inflation-map.html`, `_includes/inflation-country-chart.html`, `_includes/inflation-ranking.html`, `assets/js/inflation-by-country.js` | The inflation map, the comparison chart and the table of all countries (see "Inflation by country"). The script is loaded only by pages with one of them; both read fine without it |
| `_data/inflation_by_country.json`, `assets/data/inflation-by-country.json` | The inflation page's data, written by `scripts/update-inflation-data.py`. Don't edit by hand |
| `_includes/minimum-wage-map.html`, `_includes/minimum-wage-compare.html`, `_includes/minimum-wage-table.html`, `assets/js/minimum-wage-europe.js` | The minimum wage map, the two-country comparison and the table of all countries (see "Minimum wages in Europe"). The script is loaded only by pages with one of them; all three read fine without it |
| `_data/minimum_wage_europe.json`, `assets/data/minimum-wage-europe.json` | The minimum wage page's data, written by `scripts/update-minimum-wage-data.py`. Don't edit by hand |
| `_data/minimum_wage_national.yml` | Ireland's and Spain's legal rates, typed by hand from the laws. Check by its `review_by` date, which the review-date check reads |
| `_includes/price-levels-map.html`, `_includes/price-levels-compare.html`, `_includes/price-levels-table.html`, `assets/js/price-levels-europe.js` | The price levels map, the two-country comparison and the table of all countries (see "Cheapest and most expensive countries in Europe"). The script is loaded only by pages with one of them; all three read fine without it |
| `_data/price_levels_europe.json`, `assets/data/price-levels-europe.json` | The price levels page's data, written by `scripts/update-price-levels-data.py`. Don't edit by hand |
| `_data/review_dates.yml` | The facts typed by hand that go out of date, each with the date to check it by (see "Review dates") |
| `scripts/`, `tests/` | The data update scripts, the review-date check and the tests. Not published |
| `.github/workflows/` | The update of the oil and ECB data on the 2nd and the 18th of each month and of the old-vs-new, inflation-by-country, minimum wage and price level data on the 18th, with the review-date check; the twice-weekly update of the fuel prices; the Sunday rebuild that publishes scheduled posts; and the IndexNow send every three hours (see "Bing and the other search engines") |
| `a11f69604f3e48681b6dded293950c9d.txt` | The IndexNow key file. Don't rename, edit or delete it |
| `assets/fonts/` | Archivo and Besley, hosted here so visitors' browsers never contact Google |
| `assets/brand/` | The approved identity: `wordmark.svg`, `gateway.svg` and `favicon.svg`. Don't edit these by hand |
| `assets/img/guides/` | Images that belong to the articles |
| `assets/img/og-default.png` | The picture shared links show for any page without its own `image` (1200×630) |

## Preview on your own computer (optional)

You don't need this, because GitHub builds the site for you. On a Mac, the built-in Ruby is enough. Once, install Bundler and the site's gems (they go into your home folder, not this one):

```bash
gem install --user-install bundler -v 2.4.22
```

```bash
~/.gem/ruby/2.6.0/bin/bundle _2.4.22_ config set --local path ~/.gem/money-old-and-new-site/bundle
```

```bash
~/.gem/ruby/2.6.0/bin/bundle _2.4.22_ install
```

Then, each time you want to preview, run this in this folder:

```bash
~/.gem/ruby/2.6.0/bin/bundle _2.4.22_ exec jekyll serve --config _config.yml,_config.preview.yml --destination ~/Library/Caches/money-old-and-new-site/_site
```

and open `http://localhost:4000`. The built pages go to `~/Library/Caches`, so nothing extra appears in this folder.

## Good to know

- **Commercial use:** GitHub's rules say Pages isn't meant for sites whose main purpose is commercial transactions. A newsletter and portfolio are fine. If you ever sell something, keep the checkout on Substack, Gumroad or Lemon Squeezy, not on this site. If you'd rather avoid the question entirely, Cloudflare Pages or Netlify can host this same repository.
- **No tracking cookies:** the site sets no cookies. The only analytics option is Cloudflare Web Analytics (see "Analytics"), off until you add its token.

## Gold versus stocks: private local preview

The full calculator at `/data/euro-inflation-calculator/` can now show a two-asset
preset with the same engine and chart. It is gated behind `gold_stocks_preview`,
which is enabled only by `_config.gold-stocks-preview.yml`, not the production
configuration. Do not publish the preview build. No new indexed asset-pair page,
export endpoint or updater was added.

Build locally with the existing Ruby/Bundler setup:

```sh
bundle _2.4.22_ exec jekyll serve --host 127.0.0.1 --port 4007 --config _config.yml,_config.gold-stocks-preview.yml --destination /tmp/money-gold-stocks-preview
```

Choose **Gold versus stocks** in the Comparison control. Start/end months,
amount, lump sum/monthly purchases, real/nominal mode and stock benchmark are
preserved when switching views. Real figures are in the selected end month's
euros, including each contribution. Monthly buying includes both endpoint
months; the last purchase earns no return. A gap anywhere in either series
blocks the pair rather than changing dates or comparing unequal windows.
The full view still opens by default, and its original production behaviour is
unchanged when the preview setting is absent.

The share link is the public one described under "End month and share link". On
a public page a gold-versus-stocks link shows every asset for the same dates, with a note.

For an article, use the compact wrapper (it emits nothing in production):

```liquid
{% include gold-stocks-comparison.html id="article-gold-stocks" %}
```

It reuses `old-new-calculator.html` with the pair preset and folded source notes.
Use a distinct id for each instance. The chart retains arrow/Page Up/Page Down/
Home/End support. The comparison table includes balances, gain relative to
contributions, annualised returns, largest falls and first within-window
recovery of the prior high; the expandable monthly table is a chart alternative.
No JavaScript retains the stored default table, explicitly described as the
default case rather than a reconstructed share link.

Run `node tests/gold-stocks.cjs` for synthetic hand-worked endpoint, contribution,
real/nominal, drawdown/recovery, missing-data, annual-return and link cases, plus
independent unit-sum checks on the stored history. Synthetic data lives only in
`tests/`, which Jekyll excludes. Use normal production and preview builds to
verify the release gate.

## Gold-only view: local preview

`_includes/gold-return-calculator.html` is a gold-only view of the calculator, with its own form, chart and monthly table. It isn't on the public site: `data/euro-inflation-calculator.html` mounts it only when `gold_return_preview: true`, which only `_config.preview.yml` sets. It works in euros, because `assets/data/old-new.json` holds gold in euros only.

It reuses `calculate()` and the chart in `assets/js/old-new-calculator.js`. Leaving out the engine's optional `end` and `assets` gives the full comparison. Purchases and valuations use monthly-average gold prices, never month-end trades. Tests: `node tests/gold-return.cjs`.
