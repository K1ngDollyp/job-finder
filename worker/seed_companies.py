from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Company
from app.services.normalizer import normalize_company

SEED_COMPANIES: list[tuple[str, str, str]] = [
    ("Stripe", "greenhouse", "stripe"),
    ("GitLab", "greenhouse", "gitlab"),
    ("Automattic", "greenhouse", "automattic"),
    ("Zapier", "greenhouse", "zapier"),
    ("Linear", "ashby", "linear"),
    ("Vercel", "greenhouse", "vercel"),
    ("Supabase", "ashby", "supabase"),
    ("Figma", "greenhouse", "figma"),
    ("Notion", "ashby", "notion"),
    ("Airbnb", "greenhouse", "airbnb"),
    ("Coinbase", "greenhouse", "coinbase"),
    ("Datadog", "greenhouse", "datadog"),
    ("Cloudflare", "greenhouse", "cloudflare"),
    ("HashiCorp", "greenhouse", "hashicorp"),
    ("Elastic", "greenhouse", "elastic"),
    ("Grafana Labs", "greenhouse", "grafanalabs"),
    ("PostHog", "ashby", "posthog"),
    ("Deel", "ashby", "deel"),
    ("Remote.com", "greenhouse", "remotecom"),
    ("Oyster", "ashby", "oyster"),
    ("Doist", "greenhouse", "doist"),
    ("Buffer", "greenhouse", "buffer"),
    ("Basecamp", "greenhouse", "basecamp"),
    ("Ghost", "greenhouse", "ghost"),
    ("DuckDuckGo", "ashby", "duckduckgo"),
    ("Mozilla", "greenhouse", "mozilla"),
    ("Sentry", "greenhouse", "sentry"),
    ("PlanetScale", "ashby", "planetscale"),
    ("Neon", "ashby", "neon"),
    ("Render", "ashby", "render"),
    ("Fly.io", "ashby", "flyio"),
    ("Retool", "greenhouse", "retool"),
    ("Airtable", "greenhouse", "airtable"),
    ("Miro", "greenhouse", "miro"),
    ("Loom", "greenhouse", "loom"),
    ("Webflow", "greenhouse", "webflow"),
    ("Shopify", "greenhouse", "shopify"),
    ("Kraken", "lever", "kraken"),
    ("Binance", "lever", "binance"),
    ("Netflix", "lever", "netflix"),
    ("Spotify", "lever", "spotify"),
    ("Discord", "greenhouse", "discord"),
    ("Reddit", "greenhouse", "reddit"),
    ("Dropbox", "greenhouse", "dropbox"),
    ("Twilio", "greenhouse", "twilio"),
    ("Okta", "greenhouse", "okta"),
    ("MongoDB", "greenhouse", "mongodb"),
    ("Confluent", "greenhouse", "confluent"),
    ("Snowflake", "greenhouse", "snowflake"),
    ("Databricks", "greenhouse", "databricks"),
    ("Anthropic", "greenhouse", "anthropic"),
    ("OpenAI", "ashby", "openai"),
]


async def seed_companies_if_empty(db: AsyncSession) -> int:
    """Seed 50+ remote-friendly companies if none have ATS tokens yet."""
    existing = (
        await db.execute(select(Company).where(Company.ats_token.is_not(None)).limit(1))
    ).scalar_one_or_none()
    if existing:
        return 0

    added = 0
    for name, ats_type, ats_token in SEED_COMPANIES:
        norm = normalize_company(name)
        found = (
            await db.execute(select(Company).where(Company.normalized_name == norm))
        ).scalar_one_or_none()
        if not found:
            db.add(
                Company(
                    name=name,
                    normalized_name=norm,
                    ats_type=ats_type,
                    ats_token=ats_token,
                )
            )
            added += 1
    await db.commit()
    return added
