# jam-booker

Watches rehearsal-room booking calendars and alerts the band the moment a
wanted slot opens. Read-only: it never books, never creates accounts, never
messages a room.

## What it looks for

`jambooker/config.py`: Sunday-Thursday, start 21:00 or 22:00, two hours,
14 days ahead (Israel time).

| Venue | How | Notes |
|---|---|---|
| Meteor (mthafakot.com) | Public Amelia `/slots` GET | Fixed 3h blocks; the 21:00 block counts. Server date is off by a year, so dates are filtered by our own clock. |
| Groove (groove-center.org), rooms A-F | `srb_check_availability` POST with the page nonce | 30-minute slots; all four half-hours of the window must be free. |
| ULPI (ulpi.co.il), Tel Aviv | `/api/studio/calendar/month` GET | Free ranges per date; the whole window must sit inside one. |
| HaDuvdevan, Kiryat Ono (Plannie) | `users/cw/<name>` GET + `events/anyStation` POST | Start times offered for the 2-hour service. No keyboard on site. |
| Imagine, Ra'anana (Plannie), Black and Red rooms | same | One 2-hour service per room. Drum kit not confirmed yet. |

## How alerts work

Each run compares open slots with the previous run (`state/open_slots.json`,
kept in the GitHub Actions cache). Only slots that were not open last time
alert. A slot that gets booked and frees up again alerts again. The very first
run only records a baseline.

Notifiers live in `jambooker/notifiers/` behind one method, `notify(slots)`:

- `ConsoleNotifier`: always on, prints to the run log.
- `WhatsAppCloudNotifier`: official WhatsApp Business Cloud API, one template
  message per band member. Off unless the repo variable `WA_ENABLED=1` and the
  secrets `WA_TOKEN`, `WA_PHONE_NUMBER_ID`, `WA_RECIPIENTS` are set.
  Phone numbers and tokens go only in GitHub secrets, never in the repo.

## Where it runs

`.github/workflows/scan.yml`: one long run scans every 15 minutes for about
5 hours, then starts the next run itself. An hourly cron is only a fallback
starter (GitHub ran a 15-minute cron here just 2-3 times a day). Only one run
is ever active. To stop scanning, cancel the active run and disable the
workflow. Pushes to `claude/**` branches run a single scan with alerts
disabled, as a smoke test.

## Run locally

```
python -m unittest discover -s tests -t .
python -m jambooker --no-notify --state /tmp/state.json
```
