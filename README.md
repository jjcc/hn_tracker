# Hacker News front-page tracker

Python 3.10+ with SQLite 3.30+. No packages or API keys required. Run from the extracted project directory. Use one collector per site. On Windows use python in place of python3.

## Start on Ubuntu

    python3 -m unittest discover -s tests -v
    python3 hn.py once
    python3 hn.py status
    python3 hn.py run

Expect 30 rows after the first successful poll. The last command runs until Ctrl+C. Restart with the same command to append. To keep it running after SSH logout, use the following instead of the foreground run.

    tmux new-session -d -s hn 'python3 -u hn.py run >> data/hn.log 2>&1'
    python3 hn.py status
    tmux send-keys -t hn C-c

The last line stops collection. A tmux session ends on reboot. Check status periodically. If skipping the initial once command, create data first with mkdir -p data for log redirection.

## Collection

The default is one anonymous GET to https://news.ycombinator.com/ every 120 seconds. No story links or other pages are fetched. Override with --interval 180, minimum 30 per https://news.ycombinator.com/robots.txt. Repeated failures increase the delay. Use --db PATH on every command to change the database location. The default data/hn.sqlite3 is relative to hn.py.

At uninterrupted two-minute sampling expect 720 polls and 21,600 observations per day. These include repeated stories. For a consistent copy while running, use Python from this directory.

    python3 -c "import sqlite3 as s; a=s.connect('data/hn.sqlite3'); b=s.connect('hn_backup.sqlite3'); a.backup(b); b.close(); a.close()"

## Data dictionary

* polls stores request start ts (Unix UTC seconds), requested interval_s, HTTP status, error and gzip-compressed page bytes when a response body was read. A parse error preserves the body for debugging. Network errors have no page bytes.
* observations stores one row per position per valid poll. Keep story_id as the key across time. Title, URL, domain, author, displayed submission timestamp, points, comments and job flag are snapshot values. Internal links resolve to the HN domain. Discuss means zero comments. Jobs have null engagement counts. Incomplete or malformed pages are rejected as a unit.
* changes compares consecutive successful pages with no intervening failure and at most 1.5 times the configured interval. Positive places_lost means movement down. Exit means absent on the next page. The next rank and engagement deltas are unknown on exit. The latest snapshot has no forward outcome.

Optional queries are in sql/checks.sql. With the SQLite CLI use the following command.

    sqlite3 -header -column data/hn.sqlite3 ".read sql/checks.sql"

## Later analysis

Keep first sightings distinct from submission time. Stories already visible at startup have unknown entry times. Gaps and the end of collection interrupt observation. A story can leave and return between polls. Page one cannot distinguish a move to rank 31 from removal. Keep reappearances separate. For an initial comparison, group stories by starting rank and age, then examine whether prior point and comment growth predict departure. Visibility itself can drive engagement. Topic labels can be added later from saved titles and domains without changing collection.
