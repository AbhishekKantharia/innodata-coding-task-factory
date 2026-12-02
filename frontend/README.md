# Coding Task Factory — Frontend Replica

The served frontend is a verbatim replica of
<https://coding-task-factory.vercel.app/>.

- `index.html` is the production document from the live site.
- `public/assets/` contains the production JavaScript/CSS chunks.
- `public/thumbnails/`, `public/favicon.svg`, `public/logo.svg`,
  `public/og-card.svg`, and `public/proctor/` contain the live site's static
  artwork and MediaPipe proctoring assets.
- `public/assets/index-5D8h3pv-.js` is byte-identical to the live bundle except
  for its API base constant, which points at `/replica-api` instead of `/api` so
  it does not collide with this repository's own Control Room API.

## Running

```bash
npm ci
npm run dev      # http://localhost:5173
npm run build    # emits the replica into dist/
npm run preview  # serves dist/
```

`/replica-api/*` is proxied by the Vite dev/preview server (`vite.config.ts`) to
the self-hosted API in [`replica/`](../replica/README.md) at
`http://127.0.0.1:8001/api/*`; set `REPLICA_API_ORIGIN` to override the target.
On Vercel, `vercel.json` routes `/replica-api/*` to `api/replica.py`, which
serves the same backend. Authentication, challenges, courses, assessments,
certificates, and credential PDFs all come from the local SQLite database.

> `src/` still contains the original Control Room React application for
> reference, but it is no longer referenced by `index.html` or shipped in the
> build.
