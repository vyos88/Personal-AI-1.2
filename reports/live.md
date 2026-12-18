# Alpha is STANDBY BUT SERVING - DESKTOP-41HPLCN, 2026-12-18 18:29 +00:00

Written every autopilot pass (5 minutes), whether or not anything changed.

| Check | State | Detail |
|---|---|---|
| Alpha (backend, site, alpha-ai.uk) | STANDBY BUT SERVING | Alpha serves from alpha-serv-01: alpha-ai.uk 200; running HERE too: backend, site (two Alphas: queue alpha-standdown again, or alpha-standup to serve here) (checked by this pass) |
| Role | STANDBY | alpha-serv-01 serves Alpha; automatic cover: alpha-serv-01's Alpha does not answer over the tailnet, but alpha-ai.uk is served (200): not covering, that would be two Alphas (1 min ago) |
| Data copy | ON | sent 2393 file(s) to alpha-serv-01 at 2026-12-18T17:00:55Z (88 min ago) |
| Repair agent (self-heal) | OFF (standby) | off on purpose: another machine serves Alpha |
| Decks | 2 live, 2 stale, 1 down, 1 static, 1 no feed | not live: network, hardware, atlas: devices (/devices/network/topology); CrowPanel: display (LAN reads); all UI decks: site (https://127.0.0.1:4173) (checked 2026-12-18T18:14:14.211846+00:00 (14 min ago)) |
| Live sync | IN SYNC | IN SYNC: this machine runs 36f6791 of claude/frie...(30) |

