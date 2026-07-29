# MarketPulse AI — API Reference

## Base URL

```
http://localhost:8000
```

## Authentication

Admin endpoints require a JWT Bearer token obtained via `POST /admin/login`.

```
Authorization: Bearer <token>
```

Public endpoints require no authentication.

---

## Public Endpoints

### Health

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Application health check |

**Response:**
```json
{
  "status": "ok",
  "timestamp": "2026-07-14T00:00:00+00:00"
}
```

---

### Events

| Method | Path | Description |
|--------|------|-------------|
| GET | `/events` | List events with pagination, filtering, sorting |
| GET | `/events/latest` | Latest events (shortcut) |
| GET | `/events/{event_id}` | Single event by ID |

**Query Parameters for `GET /events`:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `limit` | int (1–100) | 20 | Max results |
| `offset` | int (≥0) | 0 | Results to skip |
| `country` | string | — | Filter by country |
| `source` | string | — | Filter by source name |
| `date_from` | datetime | — | Start date (ISO 8601) |
| `date_to` | datetime | — | End date (ISO 8601) |
| `sort_by` | string | `published_at` | Sort column: `published_at`, `created_at`, `source`, `id` |
| `sort_order` | string | `desc` | Sort direction: `asc`, `desc` |

**Response (EventListResponse):**
```json
{
  "total": 150,
  "limit": 20,
  "offset": 0,
  "items": [
    {
      "id": 1,
      "uuid": "abc-123",
      "title": "...",
      "summary": "...",
      "content": "...",
      "link": "...",
      "source": "RBI",
      "country": "India",
      "category": "Central Bank",
      "published_at": "2026-07-14T00:00:00+00:00",
      "fetched_at": "2026-07-14T00:01:00+00:00",
      "event_type": "rss",
      "event_hash": "sha256...",
      "created_at": "...",
      "updated_at": "..."
    }
  ]
}
```

---

### Sources

| Method | Path | Description |
|--------|------|-------------|
| GET | `/sources` | List all configured RSS sources |

---

### Intelligence (Public)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/events/{event_id}/intelligence` | Event intelligence (entities, topics, sectors, companies) |
| GET | `/events/{event_id}/reasoning` | Latest AI reasoning output for an event |
| GET | `/companies` | List all tracked companies |
| GET | `/companies/{company_id}/events` | Events linked to a company |

---

## Admin Endpoints

All admin endpoints are prefixed with `/admin` and require JWT authentication unless noted otherwise.

### Authentication

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/admin/login` | None | Obtain JWT token (OAuth2 password grant) |
| GET | `/admin/audit-logs` | Admin | View audit trail |

### System

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/admin/health` | Auth | Detailed system health (DB, scheduler, memory) |
| GET | `/admin/ingestion-runs` | Auth | Recent ingestion run history |
| GET | `/admin/metrics` | Auth | System-wide observability metrics |
| GET | `/admin/stats` | Auth | Dashboard-level aggregate statistics |

### Source Management

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/admin/sources` | Auth | All sources with metrics and health scores |
| GET | `/admin/source/{name}` | Auth | Single source detail |
| PATCH | `/admin/source/{name}` | Admin | Update source config (enable/disable, poll interval) |

### Intelligence Management

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/admin/entities` | Auth | List all entities |
| POST | `/admin/entities` | Admin | Create entity |
| GET | `/admin/topics` | Auth | List all topics |
| POST | `/admin/topics` | Admin | Create topic |
| GET | `/admin/sectors` | Auth | List all sectors |
| POST | `/admin/sectors` | Admin | Create sector |
| GET | `/admin/companies` | Auth | List all companies |
| POST | `/admin/companies` | Admin | Create company |
| GET | `/admin/event/{event_id}/intelligence` | Auth | Event intelligence detail |

### Knowledge Graph

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/admin/relationships` | Auth | List all relationships |
| POST | `/admin/relationships` | Admin | Create relationship |
| GET | `/admin/relationship/{id}` | Auth | Single relationship |
| POST | `/admin/path` | Admin | Find knowledge paths between entities |
| GET | `/admin/topic-impact/{topic_id}` | Auth | Sector impact for a topic |
| GET | `/admin/company-impact/{topic_id}` | Auth | Company impact for a topic |
| POST | `/admin/rebuild-graph` | Admin | Rebuild the entire knowledge graph |

### AI Reasoning

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/admin/reasoning/providers` | Auth | List configured AI providers |
| GET | `/admin/reasoning/runs` | Auth | Recent reasoning runs |
| GET | `/admin/reasoning/output` | Auth | Recent reasoning outputs |
| GET | `/admin/reasoning/stats` | Auth | Aggregate reasoning statistics |
| GET | `/admin/reasoning/{event_id}` | Auth | Reasoning output for specific event |
| POST | `/admin/reasoning/replay` | Admin | Re-run reasoning for an event |
| POST | `/admin/reasoning/validate` | Admin | Validate reasoning output |
| POST | `/admin/reasoning/cache/clear` | Admin | Clear reasoning cache |
| POST | `/admin/reasoning/{event_id}/trigger` | Admin | Trigger AI reasoning for event |

### Validation

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/admin/event-study/{relationship_id}` | Admin | Trigger event study |
| POST | `/admin/validation` | Admin | Trigger full validation (stub) |
| POST | `/admin/confidence` | Admin | Trigger confidence recalc (stub) |
| POST | `/admin/backtest` | Admin | Trigger backtest (stub) |
| GET | `/admin/relationship-validation/{id}` | Auth | Get validation results |

### Replay

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/admin/replay` | Admin | Replay ingestion (by event, source, date range, or failed runs) |
| POST | `/admin/reprocess-events` | Admin | Reprocess all events (stub) |

---

## Error Responses

All errors return standard JSON:

```json
{
  "detail": "Error description"
}
```

| Status | Meaning |
|--------|---------|
| 400 | Bad request / validation error |
| 401 | Unauthorized (missing or invalid token) |
| 403 | Forbidden (insufficient privileges) |
| 404 | Resource not found |
| 500 | Internal server error |

---

## Pagination

Paginated endpoints use `limit`/`offset` pattern:

```
GET /events?limit=20&offset=40
```

Response includes `total`, `limit`, and `offset` for client-side pagination.

---

## Timestamps

All timestamps are ISO 8601 with timezone (UTC):

```
"2026-07-14T00:00:00+00:00"
```
