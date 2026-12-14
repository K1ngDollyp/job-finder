# Job Sources & Terms

> Every source must have its current terms and rate limits verified before enabling. Disabled sources must be documented here with the reason.

| Source | Type | Status | Notes / Terms |
| --- | --- | --- | --- |
| RemoteOK | JSON API | Planned (Phase 2) | Visible attribution with link back required. |
| Remotive | JSON API | Planned (Phase 2) | Attribution required. Strict request limits; fetch rarely and cache. |
| We Work Remotely | RSS | Planned (Phase 2) | RSS per category. |
| Arbeitnow | JSON API | Planned (Phase 2) | Filter to remote. |
| Hacker News "Who is hiring" | HN/Algolia API | Active | Parse monthly thread comments by rules. |
| Working Nomads | JSON API | Active | Public `exposed_jobs` API (`https://www.workingnomads.com/terms`); attribution & link back preserved. |
| Greenhouse | Public JSON per company | Planned (Phase 6) | `boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true` |
| Lever | Public JSON per company | Planned (Phase 6) | `api.lever.co/v0/postings/{company}?mode=json` |
| Ashby | Public JSON per company | Planned (Phase 6) | `api.ashbyhq.com/posting-api/job-board/{name}` |
| Workable / SmartRecruiters | Public posting APIs | Planned (Phase 6) | Per-company tokens. |
| Gmail job alerts | IMAP (app password) | Planned (Phase 8) | Parse LinkedIn/Indeed alert emails from a dedicated label. Never scrape those sites. |
