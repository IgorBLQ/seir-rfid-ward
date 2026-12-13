# Test fixtures

## `mini_contacts.dat`

A small synthetic contact list in the same format as the SocioPatterns hospital-ward file:
tab-separated `t i j Si Sj`, one line per contact active during the 20-second interval
`[t - 20 s, t]`, times in seconds. It is made up by hand so that every expected value in the
tests can be computed on paper. It contains no real data.

### People

| Id | Role |
|---|---|
| 101 | NUR |
| 102 | NUR |
| 103 | NUR |
| 201 | MED |
| 301 | ADM |
| 401 | PAT |
| 402 | PAT |
| 403 | PAT |

8 people: 3 NUR, 1 MED, 1 ADM, 3 PAT.

### Contact episodes

An episode is a run of consecutive 20-second windows of the same pair.

| Pair | Window end times `t` (s) | Duration (s) | Notes |
|---|---|---|---|
| 101–401 | 20 | 20 | first meeting of this pair |
| 101–201 | 40, 60 | 40 | |
| 102–402 | 100, 120, 140 | 60 | |
| 201–301 | 200, 220, 240, 260, 280, 300 | 120 | |
| 102–103 | 220, 240 | 40 | overlaps in time with 201–301 |
| 101–401 | 400, 420 | 40 | second meeting, after a gap |
| 102–403 | 500 | 20 | written as `403 102` in the file |
| 103–402 | 7200, 7220, 7240 | 60 | |
| 401–402 | 10800 | 20 | |

21 lines (contact windows), 9 episodes, 8 distinct pairs, recorded span from t = 20 s to
t = 10800 s.

### Per person

Degree is the number of distinct partners; strength is the total contact time.

| Id | Partners | Degree | Strength (s) |
|---|---|---|---|
| 101 | 201, 401 | 2 | 100 |
| 102 | 103, 402, 403 | 3 | 120 |
| 103 | 102, 402 | 2 | 100 |
| 201 | 101, 301 | 2 | 160 |
| 301 | 201 | 1 | 120 |
| 401 | 101, 402 | 2 | 80 |
| 402 | 102, 103, 401 | 3 | 140 |
| 403 | 102 | 1 | 20 |
