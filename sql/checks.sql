-- UTC coverage and failures by day
SELECT date(ts,'unixepoch') AS day, count(*) AS polls,
       count(error) AS failures, count(*)-count(error) AS complete
FROM polls GROUP BY day ORDER BY day DESC;

-- Last valid page
SELECT rank,story_id,title,points,comments
FROM observations WHERE ts=(SELECT max(ts) FROM observations) ORDER BY rank;

-- Most recent observed departures, including possible later reappearances
SELECT datetime(next_ts,'unixepoch') AS first_missing_utc,
       story_id,title,rank AS last_rank,points,comments
FROM changes WHERE outcome='exit' AND is_job=0 ORDER BY next_ts DESC LIMIT 30;
