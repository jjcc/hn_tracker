"""Import, embed and review Hacker News titles from an offline snapshot."""
import argparse
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from .models import ModelClient, ModelError, annotate, embed_titles, embedding_config
from .report import load_vectors, review_report
from .store import backup, import_snapshot, initialize, versions_for


def client_for(stage, default_url):
    prefix = f"HN_{stage}_"
    return ModelClient(os.getenv(prefix + "URL", default_url), os.getenv(prefix + "MODEL"),
                       os.getenv(prefix + "REVISION"))


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("Expected a positive integer")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path("data/measurement/measurement.sqlite3"))
    commands = parser.add_subparsers(dest="command", required=True)
    source_parser = commands.add_parser("import", help="Back up and audit a collector database")
    source_parser.add_argument("source", type=Path)
    source_parser.add_argument("--code-revision", default="pilot-v1",
                               help="Code revision to save with the import")
    embed_parser = commands.add_parser("embed", help="Cache vectors for every title in a run")
    embed_parser.add_argument("run_id")
    embed_parser.add_argument("--batch-size", type=positive, default=8)
    review_parser = commands.add_parser("review", help="Annotate titles and write the review table")
    review_parser.add_argument("run_id")
    review_parser.add_argument("--limit", type=positive, default=41)
    review_parser.add_argument("--output", type=Path, default=Path("data/measurement/title_review.html"))
    args = parser.parse_args()
    try:
        run(args)
    except (OSError, sqlite3.Error, ValueError, ModelError) as error:
        parser.exit(1, f"measurement: {error}\n")


def run(args):
    database = args.db.resolve()
    if args.command == "import":
        source = args.source.resolve(strict=True)
        if source == database or (database.exists() and source.samefile(database)):
            raise ValueError("Use a separate measurement database")
        database.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix="hn-snapshot-") as directory:
            snapshot = Path(directory, "source.sqlite3")
            backup(source, snapshot)
            with closing(sqlite3.connect(database)) as db:
                initialize(db)
                print(import_snapshot(db, snapshot, {"importer": 1, "code_revision": args.code_revision}))
        return

    with closing(sqlite3.connect(database.as_uri() + "?mode=rw", uri=True)) as db:
        versions = versions_for(db, args.run_id)
        if not versions:
            raise ValueError("Run ID has no imported stories")
        embedding = client_for("EMBED", "http://127.0.0.1:18181/v1")
        if args.command == "embed":
            embed_titles(db, versions, embedding, args.batch_size)
            print(f"Embeddings are ready for {len(versions)} imported versions")
            return
        output = args.output.resolve()
        if output.suffix.lower() != ".html":
            raise ValueError("Review output must have an .html extension")
        if output.exists() and output.samefile(database):
            raise ValueError("Use a separate output file")
        annotation = client_for("ANNOTATION", "http://127.0.0.1:18182/v1")
        pilot = versions[:args.limit]
        embedding_settings = embedding_config(embedding)
        vectors = load_vectors(db, versions, embedding_settings)
        annotation_settings = annotate(db, pilot, annotation)
        valid, flagged = review_report(
            db, run_id=args.run_id, versions=versions, pilot=pilot, vectors=vectors,
            embedding=embedding_settings, annotation=annotation_settings, path=output,
        )
        print(f"{output} ({valid}/{len(pilot)} valid, {flagged} flagged for review)")


if __name__ == "__main__":
    main()
