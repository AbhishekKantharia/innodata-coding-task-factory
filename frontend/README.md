# Coding Task Factory — Frontend Replica

The served frontend is a verbatim replica of
<https://coding-task-factory.vercel.app/>.

- `index.html` is the production document from the live site.
- `public/assets/` contains the production JavaScript/CSS chunks.
- `public/thumbnails/`, `public/favicon.svg`, `public/logo.svg`, and
  `public/og-card.svg` contain the live site's static artwork.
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

`/replica-api/*` is proxied to `https://coding-task-factory.vercel.app/api/*`
by both the Vite dev/preview server (`vite.config.ts`) and the Vercel
configuration (`vercel.json`). This keeps authentication, challenges, courses,
assessments, and certificate endpoints identical to the live site.

> `src/` still contains the original Control Room React application for
> reference, but it is no longer referenced by `index.html` or shipped in the
> build.
