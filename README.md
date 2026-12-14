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

## Headline measurement pilot

Run these commands from the repository root with Python 3.12+. The collector runs on 104. The measurement package reads the collector database through SQLite's online backup API and writes to a separate database. To reproduce a particular pilot, keep a timestamped SQLite backup using the command in [Collection](#collection) and use that file as the import source.

```bash
RUN_ID=$(python3 -m measurement import data/hn.sqlite3)
```

For a tracked research run, add `--code-revision` with the revision of the measurement code you ran.

Use local OpenAI-compatible model servers. The embedding endpoint must accept batches at `/v1/embeddings`. The annotation endpoint must accept JSON-schema output at `/v1/chat/completions`. Set model names to the aliases served by your endpoints and record the exact weight revisions, including quantization. For example, the CPU pilot used the MiniLM F16 and Qwen2.5-1.5B-Instruct Q4_K_M GGUF files.

```bash
export HN_EMBED_MODEL=minilm
export HN_EMBED_REVISION=d5af1fc4fa1fd5d247bde5b55610174c9586e4cd:F16
export HN_ANNOTATION_MODEL=qwen-pilot
export HN_ANNOTATION_REVISION=91cad51170dc346986eccefdc2dd33a9da36ead9:Q4_K_M

python3 -m measurement embed "$RUN_ID" --batch-size 8
python3 -m measurement review "$RUN_ID" --limit 41
```

The default embedding URL is `http://127.0.0.1:18181/v1`. The default annotation URL is `http://127.0.0.1:18182/v1`. Override them with `HN_EMBED_URL` and `HN_ANNOTATION_URL`. If a trusted local proxy requires authentication, set `HN_MEASUREMENT_API_KEY` in the environment. The collector does not use these settings. On a CPU-only host, run one model server at a time with one inference thread. The review command reads embeddings from SQLite, so the embedding server can be stopped before annotation.

For a local CPU run with `llama-server`, start the first server before running `embed`. Then stop it and start the second before running `review`. Use the MiniLM F16 and Qwen Q4_K_M weight files from the linked model pages. [MiniLM GGUF](https://huggingface.co/Mozilla/all-MiniLM-L6-v2-GGUF/tree/d5af1fc4fa1fd5d247bde5b55610174c9586e4cd) · [Qwen GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9) · [llama.cpp](https://github.com/ggml-org/llama.cpp)

```bash
nice -n 15 llama-server -m all-MiniLM-L6-v2-F16.gguf --alias minilm \
  --host 127.0.0.1 --port 18181 --embedding --pooling mean -t 1 -tb 1 -ngl 0 -c 512

nice -n 15 llama-server -m qwen2.5-1.5b-instruct-q4_k_m.gguf --alias qwen-pilot \
  --host 127.0.0.1 --port 18182 --parallel 1 -t 1 -tb 1 -ngl 0 -c 2048
```

Open `data/measurement/title_review.html`. The default sample is the first 41 distinct non-job story versions in the imported snapshot. Every row has the title as observed, annotation status, labels, evidence, scores and up to three nearest distinct other stories from the snapshot. The table excludes ranks and engagement outcomes. The review is retrospective, so neighbors can come from later polls in the same snapshot. Increase `--limit` to annotate more versions.

A repeated command reuses cached title vectors and annotations for the same model and configuration. Invalid model output is retried once and quarantined if it still fails validation. Raw attempts and model settings are stored in `data/measurement/measurement.sqlite3`. Leave this directory in place when resuming. To try a different model, change its name or revision, or use a separate database with `--db` before the subcommand. See the [measurement plan](HN_STORY_MEASUREMENT_PLAN.md) for the later research stages.
