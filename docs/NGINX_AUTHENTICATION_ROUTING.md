# Nginx Authentication Routing - CareBridge AI

## Intended Request Flow

```
Browser
  |
  v
Nginx (same origin)
  |
  +---------------------+
  | Frontend static     |
  | assets (HTML, CSS,  |
  | JS, images)         |
  +---------------------+
  |
  v
  +---------------------+
  | /api/* requests ---> FastAPI backend |
  +---------------------+
```

Both frontend and API share the same origin. Nginx routes `/api/*` to FastAPI. Cookies are set on the shared origin, so they are automatically included in all same-origin requests via `credentials: 'include'`.

## Cookie Preservation

Because frontend and API share the same origin:

- Session cookie (`session_token`) set on the origin is automatically included by the browser in all same-origin requests with `credentials: 'include'`
- CSRF cookie (`csrf_token`) similarly included; read by JS via `document.cookie`
- No additional header configuration needed for cookie transmission

## Nginx Configuration (Typical)

```nginx
server {
    listen 443 ssl;
    server_name carebridge.ai;

    ssl_certificate /etc/ssl/fullchain.pem;
    ssl_certificate_key /etc/ssl/privkey.pem;

    # Frontend root serving
    location / {
        root /usr/share/carebridge/frontend/dist;
        try_files $uri $uri/ /index.html;
    }

    # API proxy to FastAPI
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Preserve cookies (same-origin means they're already sent)
        # No SameSite bypass needed because origin is same
    }
}
```

## Production Cookie Settings (Configured via FastAPI Response)

| Setting | Value | Source |
|---|---|---|
| `session_token` cookie | HttpOnly; Secure; SameSite=Lax; Path=/ | FastAPI `Response.set_cookie()` |
| `csrf_token` cookie | Not HttpOnly; Secure; SameSite=Lax; Path=/ | FastAPI `Response.set_cookie()` |
| `Domain` | not set (host-only) | Unless subdomain sharing needed |
| `Max-Age` | `session_absolute_timeout_hours * 3600` | From config |

## Local Development (Vite Proxy)

When developing locally, Vite dev server proxies `/api` to FastAPI:

```js
// vite.config.ts
export default defineConfig({
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        secure: false,
      },
    },
  },
});
```

Because the Vite proxy front-end and backend are on different origins during dev, cookies must be handled differently:

- Frontend sets `credentials: 'include'` on fetch requests
- Browsers enforce SameSite=Lax for cross-origin cookies; development may need `SameSite=None; Secure`
- For local HTTP (not HTTPS), `Secure` should be `false` in config

## Same-Origin Validation Checklist

- [ ] Frontend routes resolve correctly
- [ ] API requests reach FastAPI
- [ ] Authentication cookies are preserved (browser sends them automatically for same-origin)
- [ ] CSRF cookie readable by JS (`SameSite=Lax`, not `HttpOnly`)
- [ ] Cookie Path is correct (`/`)
- [ ] HTTPS-related production cookie settings configurable (`COOKIE_SECURE`, `COOKIE_SAMESITE`)
- [ ] No accidental cross-origin dependency exists (frontend base URL != API base URL in production)
- [ ] Do not weaken security headers to make authentication work

## Nginx Not Validated Unless Tested

This document reports the architecture design. Actual Nginx validation requires a running Nginx instance with the config above and testing via `curl -b session_token=... -H "X-CSRF-Token: ..."`.