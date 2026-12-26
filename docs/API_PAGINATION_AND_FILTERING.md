# API Pagination and Filtering - CareBridge AI Phase 7

## Overview
This document defines the pagination, filtering, and sorting conventions for all CareBridge AI API endpoints.

### 1. Pagination

#### Query Parameters

| Parameter | Type | Default | Min | Max | Description |
|---|---|---|---|---|---|
| limit | int | 20 | 1 | 100 | Maximum items per page |
| offset | int | 0 | 0 | - | Number of items to skip |

#### Response Format

```json
{
  "items": [...],
  "total": 123,
  "limit": 20,
  "offset": 0
}
```

#### Fields
| Field | Type | Description |
|---|---|---|
| items | array | List of entities for this page |
| total | integer | Total number of matching entities |
| limit | integer | Requested limit (clamped to max 100) |
| offset | integer | Requested offset |

#### Default Behavior
- Default limit: 20
- Default offset: 0
- Maximum limit: 100
- Clients should respect the limit parameter

#### Invalid Parameters
- `limit > 100`: Clamped to 100
- `limit < 1`: Clamped to 1
- `offset < 0`: Clamped to 0
- Non-integer values: Return 422 Validation Error

#### Empty Results
- Empty item list returned with total=0
- Not treated as error (200 OK with empty items)
- Clients should handle empty lists gracefully

### 2. Sorting

#### Default Ordering
- Entities ordered by `created_at` descending (newest first)
- Stable ordering guaranteed by primary key as tiebreaker

#### Sort Parameters (Where Supported)
| Parameter | Type | Values | Description |
|---|---|---|---|
| sort_by | string | whitelisted fields | Field to sort by |
| sort_dir | string | asc, desc | Sort direction |

#### Whitelisted Sort Fields
- `created_at`: Entity creation timestamp
- `updated_at`: Entity last update timestamp
- `scheduled_at`: Appointment scheduled time
- `due_at`: Follow-up due time
- `uploaded_at`: Report upload time
- `assigned_at`: Assignment creation time
- `assessed_at`: Priority assessment time

#### Default Sort Direction
- Descending (newest first) for all entities
- Can be overridden with `sort_dir=asc`

#### Invalid Sort Parameters
- Unrecognized sort fields: Ignored, default ordering applied
- Invalid sort direction: Ignored, default applied
- No sort parameter: Default ordering (created_at desc)

### 3. Filtering

#### Supported Filters

##### Status Filtering
| Entity | Parameter | Allowed Values |
|---|---|---|
| Assignments | status | active, inactive |
| Reports | upload_status | uploaded, pending, processing, completed |
| Reports | review_status | pending, reviewed |
| Consents | status | granted, withdrawn |
| Consents | consent_type | (varies) |
| Referrals | status | created, pending, in_progress, completed, cancelled |
| Appointments | appointment_status | scheduled, confirmed, completed, cancelled, rescheduled |
| Follow-ups | status | pending, completed, cancelled, overdue |
| Notifications | read_at | null (unread), not null (read) |

#### Filter Conventions
- Single value per filter parameter
- Case-sensitive unless normalized
- AND logic: All filter conditions must pass
- OR logic: Not supported in Phase 7
- No filters: All entities returned with default ordering

#### Invalid Filter Parameters
- Unrecognized filter fields: Return 422 Validation Error
- Whitelisted filters only accepted
- Invalid filter values: Return 422 Validation Error
- Case sensitivity: Defined per filter (typically case-insensitive for strings)

#### Filter Examples
```
GET /api/v1/referrals?status=created
GET /api/v1/appointments?appointment_status=scheduled&limit=10
GET /api/v1/consents?status=granted&consent_type=ai_processing
```

### 4. Endpoint-Specific Pagination

#### Patient Reports
```
GET /api/v1/patients/me/reports?limit=20&offset=0
```
- Returns: `{"items": [...], "total": N, "limit": N, "offset": N}`

#### Patient Consents
```
GET /api/v1/patients/me/consents?limit=20&offset=0
```

#### Doctor Reports
```
GET /api/v1/doctors/me/reports?limit=20&offset=0
```

#### Reports Consents
```
GET /api/v1/reports/{report_id}/consents?limit=20&offset=0
```

#### Assignments
```
GET /api/v1/assignments?status=active&limit=20&offset=0
```

#### Referrals
```
GET /api/v1/referrals?status=created&limit=20&offset=0
```

#### Appointments
```
GET /api/v1/appointments?appointment_status=scheduled&limit=20&offset=0
```

#### Follow-ups
```
GET /api/v1/follow-ups?status=pending&limit=20&offset=0
```

#### Notifications
```
GET /api/v1/notifications?limit=20&offset=0
```

#### Admin Endpoints
```
GET /api/v1/admin/users?limit=20&offset=0
GET /api/v1/admin/doctors?limit=20&offset=0
GET /api/v1/admin/assignments?limit=20&offset=0
GET /api/v1/admin/audit-events?limit=20&offset=0
```

### 5. Client Guidelines

#### Best Practices
1. Always specify `limit` and `offset` for large datasets
2. Use default values (limit=20) for initial page load
3. Implement client-side pagination with next/prev buttons
4. Handle empty results gracefully
5. Show total count for user feedback
6. Respect maximum page size (100)

#### Performance Considerations
- Use appropriate page sizes (20-50 recommended)
- Avoid very large offsets for deep pagination
- Consider cursor-based pagination for very large datasets (future enhancement)
- Cache frequently accessed pages

#### Error Handling
- 422 for invalid pagination parameters
- Empty list with total=0 for no results
- Handle network errors gracefully
- Retry on transient failures

### 6. Implementation Details

#### SQLAlchemy Query Pattern
```python
# Count total matching records
total = query.count()

# Apply pagination
items = query.offset(offset).limit(limit).all()

# Return response
return {
    "items": items,
    "total": total,
    "limit": limit,
    "offset": offset,
}
```

#### Clamping Strategy
```python
# Clamp limit to valid range
limit = max(1, min(limit, 100))

# Clamp offset to valid range
offset = max(0, offset)
```

#### Default Ordering
```python
# Apply default ordering
query = query.order_by(Model.created_at.desc())
```

#### Filter Application
```python
# Apply filters conditionally
if status:
    query = query.filter(Model.status == status)
```

### 7. Summary Checklist

#### Pagination
- [ ] limit parameter (default 20, max 100)
- [ ] offset parameter (default 0)
- [ ] Total count included in response
- [ ] Invalid parameters return 422
- [ ] Empty results return 200 with empty items
- [ ] Clamping for out-of-range values

#### Sorting
- [ ] Default: created_at descending
- [ ] Stable ordering (primary key tiebreaker)
- [ ] Whitelisted sort fields only
- [ ] Invalid sort params ignored
- [ ] Sort direction: asc/desc

#### Filtering
- [ ] Status filtering where applicable
- [ ] Whitelisted filter fields only
- [ ] Invalid filters return 422
- [ ] AND logic for multiple filters
- [ ] No filters returns all entities

#### Client Integration
- [ ] Use appropriate page sizes
- [ ] Handle empty results
- [ ] Show total count
- [ ] Respect max page size
- [ ] Implement next/prev navigation