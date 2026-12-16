# MVP traceability

| Report 5 feature | Requirement | Implemented behavior | Demo evidence |
|---|---|---|---|
| F01 Online registration | FR-01, NFR-02 | Required name/email/phone/password; validation; duplicate email/phone rejected; timestamped record | Register valid user, then try duplicate |
| F02 Centralized client record | FR-02, NFR-02 | Staff-only client list, search and status/notes maintenance | Receptionist opens Client records |
| F03 Availability calendar | FR-03, NFR-01 | Staff creates trainer slots; clients see free future slots | Add slot, filter by trainer |
| F04 Conflict-free booking + confirmation | FR-04, FR-05, NFR-03 | Transactional re-check, one active appointment per slot, booking reference, email confirmation record | Book once, try same slot from second client, refresh |

The four actors from Assignment 4 have application roles: `client`, `receptionist`, `trainer`, and `manager` (displayed as Club Manager). Trainers are linked to their own profile for schedule and appointment access. Only receptionists and managers can access centralized client records.

## Assignment 6 data/KPI alignment
- KPI-1 onboarding speed: registration timestamp to first non-cancelled booking timestamp. The KPI endpoint reports the mean minutes; use pilot data to evaluate the target after the pilot.
- KPI-2 double-booking rate: active appointments per trainer slot; enforced as zero by unique slot ownership and transactional checks.
- KPI-3 no-show rate: appointment status supports `attended` and `no_show`; staff can update these through Django Admin during pilot data collection. It is a measurement/decision trigger for Version 2 SMS, not an MVP feature.
- Email failure rate: `Confirmation.message_status` records sent/logged/failed attempts.
- Onboarding speed: the KPI endpoint reports mean minutes from registration to first non-cancelled appointment; it is `null` until there is eligible demo/pilot activity.

The app does not claim a real pilot KPI result from synthetic demo data.
