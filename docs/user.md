# User Guide: Bullet Bank

## What is the bullet bank?

The bullet bank is a set of raw achievements and resume bullets that the engine uses as retrieval context (RAG). It should contain **only** content you are willing to insert into a resume.

## Recommended format

- 1–5 text files.
- Use one bullet or sentence per line.
- Keep each line focused on a single achievement or capability.

Example:

```
Reduced API latency by 35% by introducing Redis caching and async IO.
Built TypeScript dashboards with React and D3 for finance analytics.
Led a 6-person team through a cloud migration to AWS.
```

## What not to include

- Sensitive information you do not want in a resume.
- Proprietary customer names.
- Inaccurate claims or metrics.
- Anything you are not prepared to verify.

## Ingestion tips

- Combine bullet sources from multiple roles into a single set of files.
- Keep the language concise and action-focused.
- Rebuild the vector index after large updates.
