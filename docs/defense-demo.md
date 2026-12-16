# Six-minute live demo runbook

Use fictional seeded data only. Sign in as `client@apex.test` with the demo-only password chosen during seeding (`APEX_DEMO_PASSWORD`).

1. **Problem (30 sec):** paper forms, spreadsheet re-entry and phone checks create onboarding delays and double-booking risk.
2. **Registration (60 sec):** show `/register`, submit a new fictional member. Explain required fields, email/phone format and duplicate prevention. An incomplete form creates no record.
3. **Availability (60 sec):** sign in as client and open Book a session. Select a trainer and review available time slots.
4. **Booking (90 sec):** confirm one slot. Show booking reference and confirmation. In console email mode, show the email body in backend logs; for real SMTP, configure `.env` first.
5. **Exception (60 sec):** attempt to book the same slot from another client account. Expected: HTTP 409 and “This slot is no longer available”; only one appointment row exists.
6. **Roles and persistence (40 sec):** show Client, Receptionist, Personal Trainer, Club Manager. The trainer can manage only their own availability. Refresh the page and show the appointment remains. Django Admin is at `/admin/` after creating a superuser.
7. **Wrap-up (40 sec):** F01–F04 plus trainer-owned availability maintenance are delivered. F05 SMS reminders, F07 trainer substitution, F08 payment and F09 analytics remain outside the MVP.

## Q&A topics
- Why re-check at confirmation? Availability can change between listing and clicking; booking must enforce the business rule at write time.
- How prevent duplicates? Unique email/phone validation at registration plus database-backed one-to-one client record.
- How persist? PostgreSQL volume in Docker Compose; SQLite file in local mode.
- Verification vs validation? Verification checks FR/acceptance criteria (e.g. one booking per slot); validation checks whether onboarding is under 15 minutes and reception no longer needs phone checks.
- What is not included? SMS reminders, trainer self-service, substitution, payment gateway and analytics dashboard.
- Limitations? Club must confirm mandatory fields, slot length, and SMTP account; the demo uses implementation defaults.
