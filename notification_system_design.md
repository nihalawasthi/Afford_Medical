# Stage 1

## Notification System REST API Design

Base path: /api/v1

Authentication header (pre-authorized users only):
- x-user-id: <student_id>
- x-user-role: student | hr | admin

### 1. List notifications for current user
- Method: GET
- Endpoint: /api/v1/notifications
- Query params:
  - unreadOnly: true|false
  - type: Placement|Result|Event
  - limit: integer
  - cursor: opaque_cursor
- Request headers:
  - x-user-id
  - x-user-role
  - x-request-id
- Response 200:
```json
{
  "items": [
    {
      "id": "uuid",
      "studentId": 1042,
      "notificationType": "Placement",
      "title": "Campus Hiring Drive",
      "message": "CSX Corporation hiring",
      "isRead": false,
      "createdAt": "2026-04-22T17:49:42Z"
    }
  ],
  "nextCursor": "opaque_cursor_or_null"
}
```

### 2. Mark notification as read
- Method: PATCH
- Endpoint: /api/v1/notifications/{notificationId}/read
- Request headers:
  - x-user-id
  - x-request-id
- Response 200:
```json
{
  "id": "uuid",
  "isRead": true,
  "readAt": "2026-04-22T18:10:00Z"
}
```

### 3. Mark all as read
- Method: POST
- Endpoint: /api/v1/notifications/read-all
- Request headers:
  - x-user-id
  - x-request-id
- Response 200:
```json
{
  "updatedCount": 142
}
```

### 4. Create notification (HR/Admin)
- Method: POST
- Endpoint: /api/v1/notifications
- Request headers:
  - x-user-id
  - x-user-role
  - x-request-id
- Request body:
```json
{
  "notificationType": "Placement",
  "title": "Placement Alert",
  "message": "Notify all students",
  "targetStudentIds": [101, 102, 103]
}
```
- Response 202:
```json
{
  "jobId": "uuid",
  "status": "queued"
}
```

### 5. Delivery status API
- Method: GET
- Endpoint: /api/v1/notifications/jobs/{jobId}
- Request headers:
  - x-user-id
  - x-request-id
- Response 200:
```json
{
  "jobId": "uuid",
  "status": "processing",
  "total": 50000,
  "processed": 15400,
  "failed": 20
}
```

### 6. Delete notification (admin)
- Method: DELETE
- Endpoint: /api/v1/notifications/{notificationId}
- Request headers:
  - x-user-id
  - x-user-role
  - x-request-id
- Response 204: no body

## Real-time Notifications Mechanism
- Transport: WebSocket for primary push, Server-Sent Events fallback.
- On login, client opens /api/v1/notifications/stream with auth headers.
- Backend publishes events through message broker channels keyed by studentId.
- Event schema:
```json
{
  "event": "notification.created",
  "data": {
    "id": "uuid",
    "studentId": 1042,
    "notificationType": "Result",
    "message": "mid-sem",
    "createdAt": "2026-04-22T17:51:30Z"
  }
}
```

# Stage 2

## Persistent Storage Choice
I recommend PostgreSQL for transactional integrity, mature indexing, partitioning, JSONB support, and reliable query planner behavior at high scale.

## Schema
```sql
CREATE TYPE notification_type AS ENUM ('Event', 'Result', 'Placement');

CREATE TABLE students (
  id BIGINT PRIMARY KEY,
  email TEXT NOT NULL UNIQUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE notifications (
  id UUID PRIMARY KEY,
  student_id BIGINT NOT NULL REFERENCES students(id),
  notification_type notification_type NOT NULL,
  title TEXT NOT NULL,
  message TEXT NOT NULL,
  is_read BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  read_at TIMESTAMPTZ NULL
);

CREATE TABLE notification_jobs (
  id UUID PRIMARY KEY,
  requested_by BIGINT NOT NULL REFERENCES students(id),
  status TEXT NOT NULL,
  total_count INT NOT NULL,
  processed_count INT NOT NULL DEFAULT 0,
  failed_count INT NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_notifications_student_read_created
  ON notifications (student_id, is_read, created_at DESC);

CREATE INDEX idx_notifications_type_created
  ON notifications (notification_type, created_at DESC);
```

## Scale Problems and Mitigations
- Problem: large table scans on unread queries.
  - Mitigation: composite indexes and pagination.
- Problem: growing write volume during bulk campaigns.
  - Mitigation: async queue workers and batched inserts.
- Problem: hot partitions and vacuum pressure.
  - Mitigation: monthly range partitioning by created_at.
- Problem: expensive full payload fetches.
  - Mitigation: avoid SELECT *, use column projection.

## Queries mapped to Stage 1 APIs
```sql
-- List notifications for user with cursor pagination
SELECT id, notification_type, title, message, is_read, created_at
FROM notifications
WHERE student_id = $1
  AND ($2::boolean IS FALSE OR is_read = FALSE)
  AND ($3::notification_type IS NULL OR notification_type = $3)
  AND ($4::timestamptz IS NULL OR created_at < $4)
ORDER BY created_at DESC
LIMIT $5;

-- Mark one as read
UPDATE notifications
SET is_read = TRUE,
    read_at = NOW()
WHERE id = $1 AND student_id = $2;

-- Mark all as read
UPDATE notifications
SET is_read = TRUE,
    read_at = NOW()
WHERE student_id = $1 AND is_read = FALSE;

-- Create one notification
INSERT INTO notifications (id, student_id, notification_type, title, message)
VALUES ($1, $2, $3, $4, $5);
```

# Stage 3

## Is the given query accurate?
Given query:
```sql
SELECT * FROM notifications
WHERE studentID = 1042 AND isRead = false
ORDER BY createdAt DESC;
```
Not exactly.
- In the original prompt text, `notificationsWHERE` appears without a space, which is a syntax error.
- In most production schemas (including the Stage 2 schema here), snake_case naming is used (`student_id`, `is_read`, `created_at`), so camelCase names are incorrect unless the table was explicitly created that way.

## Why is it slow?
- Missing composite index for filter + sort.
- SELECT * increases I/O and memory transfer.
- At 5,000,000 rows, full scan or inefficient plan becomes expensive.

## What should change?
```sql
SELECT id, notification_type, title, message, created_at
FROM notifications
WHERE student_id = 1042
  AND is_read = FALSE
ORDER BY created_at DESC
LIMIT 100;
```
Add index:
```sql
CREATE INDEX idx_notifications_student_unread_created
ON notifications (student_id, is_read, created_at DESC);
```
Likely complexity improves from near O(N log N) behavior on large scans to index-led retrieval closer to O(log N + K), where K is returned rows.

## Should we add indexes on every column?
No.
- Writes become slower due to index maintenance cost.
- Storage bloat increases.
- Planner may still ignore low-value indexes.
- Indexes must match real query patterns.

## Query: students with placement notification in last 7 days
```sql
SELECT DISTINCT student_id
FROM notifications
WHERE notification_type = 'Placement'
  AND created_at >= NOW() - INTERVAL '7 days';
```

# Stage 4

## DB overload due to fetch-on-page-load strategy
Recommended layered approach:

1. Redis cache for latest unread notifications per student.
- Pros: very low latency, major DB offload.
- Cons: cache invalidation complexity.

2. Push first, poll fallback.
- WebSocket/SSE for near-real-time updates; avoid full page reload fetch.
- Pros: fewer repeated reads.
- Cons: connection management overhead.

3. Incremental sync API.
- Return notifications only after last_seen_timestamp.
- Pros: much smaller payloads.
- Cons: client state handling needed.

4. Pagination + hard caps.
- Limit default page size (for example 20).
- Pros: predictable DB load.
- Cons: multiple calls for long history.

5. Precomputed unread counters.
- Maintain counters in Redis or summary table.
- Pros: instant badge updates.
- Cons: eventual consistency edge cases.

# Stage 5

## Shortcomings in given pseudocode
- Fully sequential and too slow for 50,000 users.
- No retry strategy for transient failures.
- No idempotency key; retries can duplicate notifications.
- No dead-letter handling for permanent failures.
- Tight coupling between email send, DB write, and app push.

## send_email failed for 200 students. What now?
- Retry failed events using exponential backoff.
- Move repeatedly failing events to dead-letter queue.
- Expose partial success in job status API.
- Allow replay of failed targets only.

## Should DB save and email send happen together?
Not in one synchronous loop.
- Persist notification intent first (system of record).
- Publish async jobs for each channel (email, in-app).
- This decouples durability from external provider failures.

## Revised pseudocode
```text
function notify_all(student_ids, message, notification_type, request_id):
    job_id = create_notification_job(request_id, total=len(student_ids), status="queued")

    for batch in chunk(student_ids, size=1000):
        enqueue("notification.persist.batch", {
            "job_id": job_id,
            "student_ids": batch,
            "message": message,
            "type": notification_type,
            "idempotency_key": hash(job_id + batch)
        })

worker notification.persist.batch:
    begin_transaction()
    for student_id in student_ids:
        upsert notification record (job_id, student_id, message, type)
        enqueue("notification.email.send", {job_id, student_id, notification_id})
        enqueue("notification.inapp.push", {job_id, student_id, notification_id})
    commit_transaction()

worker notification.email.send:
    retry with exponential backoff up to max_retries
    on permanent failure -> dead_letter_queue
    update delivery_status table

worker notification.inapp.push:
    publish to websocket/sse broker
    update delivery_status table

job updater:
    aggregate processed/success/failed counts and update notification_jobs
```

# Stage 6

## Code implementation summary
- Code file provided: priority_inbox/top10_notifications.py
- Uses Notification API data and computes top 10 by:
  - Weight: Placement > Result > Event
  - Recency: newer timestamps rank higher within/alongside weight
- Output artifacts:
  - priority_inbox/top_notifications.json
  - priority_inbox/top_notifications_output.png

## How to maintain top 10 efficiently as new notifications arrive
Use a min-heap of size 10 keyed by priority score.
- For each incoming notification:
  - Compute score in O(1)
  - If heap size < 10, push.
  - Else compare with heap minimum; replace if larger.
- Per event cost is O(log 10), effectively constant.
- Persist full stream in DB; heap acts as serving cache.
