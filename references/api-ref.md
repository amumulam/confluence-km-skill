# Confluence Data Center REST API Reference

Base URL: `https://your-confluence.example.com/rest/api`

Auth: `Authorization: Bearer <personal-access-token>` (NOT Basic auth)

---

## Create Content

**POST /content**

```bash
curl -s -X POST \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "type": "page",
    "title": "My Page Title",
    "space": {"key": "~YOUR_USER_ID"},
    "body": {"storage": {"value": "<p>Hello world</p>", "representation": "storage"}}
  }' \
  https://your-confluence.example.com/rest/api/content
```

Request body:
```json
{
  "type": "page|blogpost",
  "title": "Page Title",
  "space": {"key": "SPACE_KEY"},
  "body": {"storage": {"value": "XHTML content", "representation": "storage"}}
}
```

Response: Content object with `id`, `title`, `version.number=1`, `_links.webui`

---

## Update Content

**PUT /content/{id}**

Must include `version.number` incremented by 1 from current. Fetch current version first via GET.

```bash
curl -s -X PUT \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "id": "1593429332",
    "type": "page",
    "title": "My Page Title",
    "version": {"number": 2, "minorEdit": false},
    "body": {"storage": {"value": "<p>Updated content</p>", "representation": "storage"}}
  }' \
  https://your-confluence.example.com/rest/api/content/1593429332
```

Request body:
```json
{
  "id": "PAGE_ID",
  "type": "page|blogpost",
  "title": "Page Title",
  "version": {"number": NEW_VERSION, "minorEdit": true|false},
  "body": {"storage": {"value": "XHTML content", "representation": "storage"}}
}
```

- `minorEdit`: `true` suppresses notification emails, `false` sends notifications
- Always fetch current version first: `GET /content/{id}?expand=version`

---

## Get Content

**GET /content/{id}**

```bash
curl -s -H "Authorization: Bearer <TOKEN>" \
  https://your-confluence.example.com/rest/api/content/1593429332?expand=version,body.storage
```

Expand options:
- `version` — includes version number
- `body.storage` — includes XHTML body content
- `space` — includes space info
- Combine: `expand=version,body.storage`

Response: Full content object with metadata, version, body

---

## Search Content

**GET /content?spaceKey=X&title=Y**

```bash
curl -s -H "Authorization: Bearer <TOKEN>" \
  "https://your-confluence.example.com/rest/api/content?spaceKey=~YOUR_USER_ID&title=My%20Page&limit=10"
```

Parameters:
- `spaceKey` — filter by space
- `title` — exact title match (URL-encoded)
- `limit` — max results (default 25)
- `start` — offset for pagination

Note: `title` is exact match, not fuzzy search. For fuzzy search use CQL:
`GET /content/search?cql=title~"keyword"`

Response: `{results: [...], size: N, start: 0, limit: 25}`

---

## Delete Content

**DELETE /content/{id}**

```bash
curl -s -X DELETE \
  -H "Authorization: Bearer <TOKEN>" \
  https://your-confluence.example.com/rest/api/content/1593429332
```

Response: Empty 204 No Content on success

---

## Common Errors

| Status | Cause | Fix |
|--------|-------|-----|
| 401 | Wrong auth method or expired token | Use Bearer (not Basic), check token |
| 400 | Invalid XHTML body (malformed tags, CDATA issues) | Validate XHTML structure, see xhtml-guide.md |
| 409 | Version conflict (wrong version.number) | Fetch latest version number first, then increment |
| 404 | Page ID not found | Verify ID exists |