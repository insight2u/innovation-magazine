# Publication checks

Before every publication:

1. Verify dates, sources, media rights and the magazine identity.
2. Place a short reader-importance block after the article heading/deck. Use `article-importance-block.py` with one to three editor-verified sentences. State what changes for readers and separate proposals from adopted policy. Do not derive factual sentences from a title alone. Existing articles are not bulk-summarized.
3. Run `python scripts/publication-title-gate.py`. The reviewed baseline permits only unchanged third-party titles and compound-word contexts. Any new context stops the push and needs semantic review, never an automatic allowlist addition.
4. Inspect phone and desktop pixels. Verify links and embedded-video titles, magazine/section matching and publication dates.
5. For the general magazine, run `python scripts/sync-broadcast-rss.py` during publication. The snapshot excludes the Innovation sections; content dates and public release dates are kept separate.
6. Update the publication manifest immediately when new articles are published. A UI-only correction does not count as a new article.

Publish through `scripts/publish-checked.sh origin HEAD:main`, which runs the title gate and whitespace check before pushing. Do not rely on Git hooks: the execution environment can disable them. Preserve media on Drive and do not copy new large media into this repository.

Image credit standard: description, creator, provider, rights, verified original URL, and edits. Use `article-image-credit.py` only with inspected rights evidence. Preserve existing captions and merge manually rather than duplicate. A publicly viewable image is not automatically reusable. Keep illustration vs documentary-photo qualifications.

Innovation diagram treatment approved2026-11-29 23:46: one small white/gray/teal concept/procedure table per argument, desktop70% up to560px, phone94%, labels/captions at least12px. Illustrations76% up to600px, phone94%. Documentary photos/videos remain distinct. Preserve old figures privately. Run editorial-figure-gate.py. Approval does not extend to Macro.

Publication and revision status: always use publish-checked.sh. It rebuilds and commits the publication manifest from HTML and content commit timestamps before pushing. Layout corrections change modified_at, never published_at or the new-article count. New article HTML must carry publication metadata.

## Innovation home: today's section picks

The “오늘의 기사” grid is a view, not an eighth publishing desk or a new article. It uses today's Asia/Seoul date and only clearly dated homepage cards with the same URL and primary section in the public web ledger. Both the issue date and the published timestamp must be for that day. KST midnight never carries a previous pick forward. Songpa participates only when it has a qualifying story, with a separate local label. Cartoons, copies and held or draft stories never enter the grid. Picking a late story in the current view does not alter the 07:00 report.

For multiple same-day eligible articles in one section, the editor adds `data-today-importance="N"` (integer 1 to 100) to **each** article's normal homepage `.innovation-current-card` in that primary section when placing it. Rank reader impact first (40 points), consequence or timeliness next (35), and evidence quality and depth next (25). Use the same scale across the compared cards and avoid ranking unverified claims for drama. The browser automatically selects the highest score; a tie uses the first public timestamp, then the URL. If a contender has not been assessed, the first verified article remains until all contenders are scored; a new story does not take the spot because it was posted later. A lone eligible article needs no score. To honor a specially selected article, the editor applies that choice within its primary section and only after publication, without a separate landing copy.

After each issue or catch-up, verify the signed-out homepage shows exactly one pick per eligible desk and that each link opens the same article as its section card. Do not edit the widget by hand or add old material to fill an empty desk. Open or reload the homepage after the new edition deploys to load its current card markup.
