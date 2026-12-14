"""Render a standalone, rank-blind review table."""
import html
import json
import math
import struct
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

from .models import SCORES
from .store import digest


def nearest_titles(focal, candidates, vectors):
    scores = {}
    focal_vector = vectors[focal[6]]
    for peer in candidates:
        if peer[1] == focal[1]:
            continue
        similarity = math.sumprod(focal_vector, vectors[peer[6]])
        similarity = min(1.0, max(-1.0, similarity))
        entry = (similarity, peer[0], peer[2], peer[1])
        if peer[1] not in scores or entry > scores[peer[1]]:
            scores[peer[1]] = entry
    return sorted(scores.values(), reverse=True)[:3]


def load_vectors(db, versions, embedding):
    keys = {row[6] for row in versions}
    vectors = {
        key: struct.unpack(f"<{size}f", vector)
        for key, size, vector in db.execute(
            "SELECT input_hash, dimension, vector FROM embeddings WHERE config_hash = ?",
            (digest(embedding),),
        )
        if key in keys
    }
    if vectors.keys() != keys:
        raise ValueError("Some title embeddings are missing. Run the embed command first.")
    if len({len(vector) for vector in vectors.values()}) > 1:
        raise ValueError("The title embeddings have inconsistent dimensions")
    return vectors


def review_report(db, run_id, versions, pilot, vectors, embedding, annotation, path: Path):
    annotations = {
        key: (status, json.loads(result))
        for key, status, result in db.execute(
            "SELECT input_hash, status, result FROM annotations WHERE config_hash = ?",
            (digest(annotation),),
        )
    }
    checksum = db.execute("SELECT source_sha256 FROM runs WHERE id = ?", (run_id,)).fetchone()[0]
    headings = (
        "Story / version", "Title and domain", "Labels", "Scores", "Evidence",
        "Annotation status", "Nearest other stories and cosine",
    )
    valid_results = [
        annotations[row[7]][1] for row in pilot
        if row[7] in annotations and annotations[row[7]][0] == "valid"
    ]
    valid = len(valid_results)
    flagged = sum(result["needs_review"] for result in valid_results)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write("""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Hacker News headline review</title>
<style>
body{font:16px/1.45 system-ui,sans-serif;margin:2rem;color:#17212e;background:#f7f8fa}
h1{margin:0} code{overflow-wrap:anywhere} table{border-collapse:collapse;width:100%;background:white}
th,td{text-align:left;vertical-align:top;padding:.65rem;border-bottom:1px solid #d9dee6}
th{background:#24354a;color:white} tr:nth-child(even){background:#f0f4f8}
td small{color:#425363} ol{padding-inline-start:1.3rem;margin:0}
.scroll{overflow:auto} details{margin:1rem 0}
</style>
<h1>Hacker News headline review</h1>
""")
            file.write(f"<p>{len(pilot)} pilot versions out of {len(versions)} non-job versions. "
                       f"{valid} annotations passed format and evidence checks, "
                       f"{flagged} flagged by the model, "
                       f"{len(pilot) - valid} unavailable or quarantined.</p>")
            file.write("<p>All labels and scores are model drafts for human review. "
                       "Scores range from 0 to 4. A blank score indicates insufficient evidence. "
                       "Each neighbor is a different story drawn from the full snapshot. "
                       "Similar titles can cover different events.</p>")
            file.write(f"<details><summary>Run details</summary><p>Source SHA-256 <code>{checksum}</code></p>"
                       f"<p>Run ID <code>{run_id}</code></p>"
                       f"<pre>{html.escape(json.dumps({'embedding': embedding, 'annotation': annotation}, indent=2))}"
                       "</pre></details><div class=scroll><table><thead><tr>")
            file.write("".join(f"<th scope=col>{heading}</th>" for heading in headings))
            file.write("</tr></thead><tbody>")
            for version in pilot:
                write_row(file, version, annotations, nearest_titles(version, versions, vectors))
            file.write("</tbody></table></div>")
            file.flush()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
    return valid, flagged


def write_row(file, version, annotations, neighbors):
    version_id, story_id, title, _, domain, first_ts, _, key = version
    timestamp = datetime.fromtimestamp(first_ts, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    state, label = annotations.get(key, ("pending", None))
    labels, scores, evidence = [], [], []
    if label is not None:
        state = "Model draft"
        labels = [*label["topics"], *label["events"], *label["entities"]]
        if label["format"]:
            labels.append(label["format"])
        scores = [f"{name.replace('_', ' ')}: {label['scores'][name]}"
                  for name in SCORES if label["scores"][name] is not None]
        evidence = label["evidence"]
        if label["needs_review"]:
            state = "Flagged by model"

    def lines(values):
        return "<br>".join(html.escape(value) for value in values)

    peers = "".join(f"<li>{html.escape(title)} <small>#{story_id} · {cosine:.3f}</small></li>"
                    for cosine, _, title, story_id in neighbors)
    file.write(
        f"<tr><td>#{story_id}<br><small>{version_id[:12]}<br>{timestamp}</small></td>"
        f"<td>{html.escape(title)}<br><small>{html.escape(domain or '')}</small></td>"
        f"<td>{lines(labels)}</td><td>{lines(scores)}</td><td>{lines(evidence)}</td>"
        f"<td>{state.capitalize()}</td><td><ol>{peers}</ol></td></tr>"
    )
