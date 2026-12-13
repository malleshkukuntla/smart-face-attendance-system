# REST API (prefix `/api`, JSON, `Authorization: Bearer <token>`)
Roles: A=admin F=faculty S=student, P=public. List endpoints that paginate accept `page`, `per_page`, `sort_by`, `order`.

| Area | Endpoint | Roles |
|---|---|---|
| Public | GET `/public/options`, GET `/health` | P |
| Auth | POST `/auth/register` (student only), `/auth/faculty-request` (creates a pending request, no account), `/auth/login`, `/auth/forgot-password`, `/auth/reset-password`; GET `/auth/verify-email/<token>` | P |
| Auth | POST `/auth/logout`, `/auth/change-password`; GET `/auth/me` | A F S |
| Profile | GET/PUT `/profile`; GET `/profile/activity` | A F S |
| Calendar | GET `/holidays` (A F S); POST/PUT/DELETE `/holidays[/id]` | A |
| Academic | GET `/departments /academic-years /semesters /classes /subjects` (A F S); POST/PUT/DELETE | A |
| Assignments | GET `/faculty-assignments` (A F); POST/PUT/DELETE | A |
| Timetable | GET `/timetables` (scoped: F own, S own class, A all); POST/PUT/DELETE | A |
| Users | GET `/admin/users`, `/admin/students`, `/admin/faculty`; PUT `/admin/students/<id>`; POST/PUT `/admin/faculty`; POST `/admin/users/<id>/active`, `/admin/users/<id>/reset-link` | A |
| Users | GET `/admin/faculty-requests`; POST `/admin/faculty-requests/<id>/review` (`approved`/`rejected`) | A |
| Users | GET `/classes/<id>/students` | A, F (assigned) |
| Face | GET `/face/status`; POST `/face/consent`, `/face/enroll`; DELETE `/face` | S |
| Face | DELETE `/face/student/<id>`, POST `/face/purge-expired` | A |
| Sessions | GET `/my-assignments`; POST `/sessions`; GET `/sessions`, `/sessions/<id>/live`; POST `/sessions/<id>/stop`, `/verify`, `/manual` | F (own), A |
| Attendance | GET `/attendance` (S own only, F own sessions, A all; filters student_id class_id subject_id department_id faculty_id status date_from date_to month q session_id); PUT `/attendance/<id>` (reason required) | A F S / F A |
| Alerts | GET `/alerts` (unknown-face metadata) | F (own), A |
| Leave | POST/GET `/leaves` (S); GET `/leaves` (F assigned classes, A all); PUT `/leaves/<id>/review` | S; F A |
| Notifications | GET `/notifications`; PUT `/notifications/<id>/read`; POST `/notifications/read-all` | A F S |
| Notifications | POST `/notifications/announcement` | A |
| Reports | GET `/reports/<daily|weekly|monthly|semester|student|subject|class|department|faculty|low-attendance>?format=json|csv|pdf`; GET `/reports-records.csv` | A F (own sessions); records.csv A F S (scoped) |
| Analytics | GET `/analytics/admin`, `/analytics/faculty`, `/analytics/student` | A / F / S |
| Audit | GET `/audit-logs` | A |
| Settings | GET/PUT `/settings`; GET `/settings/public` (any role) | A |
| Backup | GET/POST `/admin/backups`; POST `/admin/backups/validate`, `/restore` | A |

Status codes: 200/201 ok, 401 unauthenticated/expired/revoked, 403 forbidden, 404 not found, 409 conflict (duplicate, active session, timetable clash), 422 validation (`errors` map), 429 rate limited, 503 models missing.
`POST /sessions/<id>/verify` body `{frames:[dataURL...5-12]}` returns `data.status` = `marked | already_marked | unknown | liveness_failed` (HTTP 200) or `low_quality | rejected` (HTTP 422).
