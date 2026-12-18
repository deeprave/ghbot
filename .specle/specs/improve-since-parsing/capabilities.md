# Proposed capability changes: activity since parsing

## Added: Activity since cutoff expressions

### Requirements

- Activity `--since`, including when routed through combo or multi-report selection, accepts ISO
  dates and date-times, positive whole-number days/weeks/months/years and `last` or `this`
  week/month/year.
- `week to date`, `month to date`, and `year to date` are aliases for the corresponding current
  calendar periods.
- Timezone-less input uses the system timezone at the specified local date; parsed cutoffs are UTC.
- Rolling month and year expressions preserve local clock time and clamp invalid month days;
  calendar expressions begin at local midnight on the previous or current week, month or year boundary.
- Invalid and unsupported expressions fail before scanning; omitted `--since` retains its existing
  thirty-day default.

### Scenarios

- Given `--since "2 weeks"`, the activity cutoff is two weeks before the invocation's instant.
- Given `--since "last month"`, the cutoff is local midnight on the first of the preceding month.
- Given `--since "this week"`, the cutoff is local midnight on the current week's Monday.
- Given `--since "year to date"`, the cutoff equals the cutoff for `this year`.
- Given a timezone-less ISO date, the cutoff is local midnight converted to UTC using that date's
  applicable system offset.
