"""
This script exports Zotero PDF attachments to a local folder, preserving the collection hierarchy.
It can be run primarily via the GUI (`gui.py`) or as a standalone CLI tool.

Features:
- Exports entire library or specific collections.
- Preserves nested collection structure.
- Filters out empty "ghost" collections.
- Reads a snapshot of the database, so Zotero can stay open.
- Skips items in the Trash.
- Incremental: a PDF already exported and unchanged is not copied again.
- Two different PDFs with the same name in one folder both survive (the second gets its attachment key).

Usage (CLI):
    python3 zotero_exporter.py --destination-dir "directoryname"
    python3 zotero_exporter.py --list-collections
    python3 zotero_exporter.py --destination-dir out --collection "Projects/Flares" --dry-run

Author: Adapted from Jaime Ruiz Serra's script.
Original Gist: https://gist.github.com/RuizSerra/6a657f6f0b2ce1e5d14a74a29fa68b8d
"""

import argparse
import contextlib
import os
import shutil
import sqlite3
import tempfile

DEFAULT_ZOTERO_PATH = os.path.expanduser("~/Zotero")

# Attachment link modes (Zotero.Attachments.LINK_MODE_*)
LINKED_FILE = 2

# PDF attachments of one collection: children of its items and PDFs filed in it directly,
# minus anything in the Trash (the attachment or its parent item).
PDF_QUERY = """
SELECT i.key, a.path, a.linkMode
FROM itemAttachments a JOIN items i ON i.itemID = a.itemID
WHERE a.contentType LIKE '%pdf'
  AND (a.parentItemID IN (SELECT itemID FROM collectionItems WHERE collectionID = ?)
       OR a.itemID IN (SELECT itemID FROM collectionItems WHERE collectionID = ?))
  AND a.itemID NOT IN (SELECT itemID FROM deletedItems)
  AND (a.parentItemID IS NULL OR a.parentItemID NOT IN (SELECT itemID FROM deletedItems))
ORDER BY i.key
"""


@contextlib.contextmanager
def open_database(zotero_base_path):
    """Open a read-only snapshot of zotero.sqlite.

    Zotero keeps its database open (and locked) while it runs, and recent changes may still sit in
    the -wal file. Copying the database together with its -wal and -shm files gives a consistent
    snapshot that never touches Zotero's own copy.
    """
    database_path = os.path.join(zotero_base_path, "zotero.sqlite")
    if not os.path.exists(database_path):
        raise FileNotFoundError(f"Zotero database not found at {database_path}")
    with tempfile.TemporaryDirectory(prefix="zotero-exporter-") as tmp:
        for suffix in ("", "-wal", "-shm"):
            if os.path.exists(database_path + suffix):
                shutil.copy2(database_path + suffix, os.path.join(tmp, "zotero.sqlite" + suffix))
        conn = sqlite3.connect(f"file:{os.path.join(tmp, 'zotero.sqlite')}?mode=ro", uri=True)
        try:
            yield conn
        finally:
            conn.close()


def get_collection_tree(cursor):
    cursor.execute("""
        SELECT collectionID, collectionName, parentCollectionID FROM collections
        WHERE collectionID NOT IN (SELECT collectionID FROM deletedCollections)
    """)
    tree = {}
    for col_id, name, parent_id in cursor.fetchall():
        tree[col_id] = {"name": name, "parent": parent_id, "children": []}
    for col_id, info in tree.items():
        if info["parent"] in tree:
            tree[info["parent"]]["children"].append(col_id)
        else:
            info["parent"] = None  # parent deleted: treat as a root
    return tree


def safe_name(name):
    """A collection name usable as a folder name."""
    return name.replace("/", "_").replace(":", "_").strip() or "_"


def build_collection_path(tree, col_id):
    path_parts = []
    current = col_id
    while current is not None:
        path_parts.insert(0, safe_name(tree[current]["name"]))
        current = tree[current]["parent"]
    return os.path.join(*path_parts)


def get_pdf_attachments(cursor, col_id):
    """(attachment key, stored path, link mode) for every PDF to export from one collection."""
    cursor.execute(PDF_QUERY, (col_id, col_id))
    return [row for row in cursor.fetchall() if row[1]]


def source_path(storage_path, key, stored_path, link_mode):
    """The file on disk for one attachment, or None if it cannot be located.

    Stored files live in storage/<attachment key>/<name>; looking them up by name alone picks the
    wrong file when two attachments share a name.
    """
    if stored_path.startswith("storage:"):
        return os.path.join(storage_path, key, stored_path[len("storage:"):])
    if link_mode == LINKED_FILE and os.path.isabs(stored_path):
        return stored_path
    return None  # "attachments:" paths are relative to Zotero's base directory, which is not in the database


def is_up_to_date(src, dest):
    if not os.path.exists(dest):
        return False
    s, d = os.stat(src), os.stat(dest)
    return s.st_size == d.st_size and int(s.st_mtime) <= int(d.st_mtime)


def new_stats():
    return {"copied": 0, "unchanged": 0, "missing": 0, "skipped": 0}


def copy_files(attachments, storage_path, dest_dir, stats, dry_run=False, logger=None):
    used = {}  # destination name -> source, within this folder and this run
    for key, stored_path, link_mode in attachments:
        src = source_path(storage_path, key, stored_path, link_mode)
        if src is None:
            stats["skipped"] += 1
            if logger:
                logger(f"Skipped (linked relative to Zotero's base directory): {stored_path}")
            continue
        if not os.path.exists(src):
            stats["missing"] += 1
            if logger:
                logger(f"Missing on disk: {src}")
            continue
        name = os.path.basename(src)
        if used.get(name, src) != src:  # a different PDF already took this name here
            stem, ext = os.path.splitext(name)
            name = f"{stem} ({key}){ext}"
        used[name] = src
        dest = os.path.join(dest_dir, name)
        if is_up_to_date(src, dest):
            stats["unchanged"] += 1
            continue
        stats["copied"] += 1
        if logger:
            logger(f"{'Would copy' if dry_run else 'Copied'}: {name}")
        if not dry_run:
            os.makedirs(dest_dir, exist_ok=True)
            shutil.copy2(src, dest)


def process_collection(cursor, tree, col_id, storage_path, dest_base_dir, stats, dry_run=False, logger=None):
    collection_rel_path = build_collection_path(tree, col_id)
    attachments = get_pdf_attachments(cursor, col_id)
    if attachments:
        if logger:
            logger(f"Processing collection: {collection_rel_path}")
        copy_files(attachments, storage_path, os.path.join(dest_base_dir, collection_rel_path), stats,
                   dry_run, logger)
    for child_id in tree[col_id]["children"]:
        process_collection(cursor, tree, child_id, storage_path, dest_base_dir, stats, dry_run, logger)


def get_collections(zotero_base_path):
    """(collectionID, "Parent/Child" path) for collections with items or sub-collections, sorted by path."""
    if not os.path.exists(os.path.join(zotero_base_path, "zotero.sqlite")):
        return []
    with open_database(zotero_base_path) as conn:
        cursor = conn.cursor()
        tree = get_collection_tree(cursor)
        cursor.execute("SELECT DISTINCT collectionID FROM collectionItems")
        with_items = {row[0] for row in cursor.fetchall()}
    collections = [(cid, build_collection_path(tree, cid)) for cid, info in tree.items()
                   if cid in with_items or info["children"]]
    return sorted(collections, key=lambda c: c[1].lower())


def find_collection(zotero_base_path, wanted):
    """A collection ID from an ID or a "Parent/Child" path (or a name, if it is unique)."""
    collections = get_collections(zotero_base_path)
    if str(wanted).isdigit():
        return int(wanted)
    matches = [cid for cid, path in collections if path == wanted]
    if not matches:
        matches = [cid for cid, path in collections if os.path.basename(path) == wanted]
    if len(matches) != 1:
        raise ValueError(f"Collection {wanted!r}: {len(matches)} matches; use --list-collections")
    return matches[0]


def run_export(zotero_base_path, destination_dir, collection_id=None, dry_run=False, logger=None):
    """Export the PDFs of one collection (and its sub-collections), or of the whole library.

    Returns counts: copied, unchanged (already exported), missing (not on disk), skipped (unsupported link).
    """
    storage_path = os.path.join(zotero_base_path, "storage")
    stats = new_stats()
    with open_database(zotero_base_path) as conn:
        if logger:
            logger(f"Reading database snapshot of: {os.path.join(zotero_base_path, 'zotero.sqlite')}")
        cursor = conn.cursor()
        tree = get_collection_tree(cursor)
        if collection_id is not None:
            collection_id = int(collection_id)
            if collection_id not in tree:
                raise ValueError(f"Collection ID {collection_id} not found.")
            if logger:
                logger(f"Filtering by collection: {build_collection_path(tree, collection_id)}")
            roots = [collection_id]
        else:
            roots = [cid for cid, info in tree.items() if info["parent"] is None]
        for col_id in roots:
            process_collection(cursor, tree, col_id, storage_path, destination_dir, stats, dry_run, logger)
    if logger:
        logger(f"{'Dry run' if dry_run else 'Export'} complete: {stats['copied']} "
               f"{'to copy' if dry_run else 'copied'}, {stats['unchanged']} unchanged, "
               f"{stats['missing']} missing, {stats['skipped']} skipped.")
        logger(f"Destination: {destination_dir}")
    return stats


def main():
    parser = argparse.ArgumentParser(description="Copy Zotero library with full collection hierarchy.")
    parser.add_argument("--zotero-base-path", default=DEFAULT_ZOTERO_PATH,
                        help="Path to Zotero data directory (contains zotero.sqlite and 'storage'). "
                             f"Default: {DEFAULT_ZOTERO_PATH}")
    parser.add_argument("--destination-dir",
                        help="Destination directory where Zotero collection structure will be copied.")
    parser.add_argument("--collection",
                        help="Export only this collection and its sub-collections: an ID or a 'Parent/Child' path.")
    parser.add_argument("--dry-run", action="store_true", help="List what would be copied; copy nothing.")
    parser.add_argument("--list-collections", action="store_true", help="Print collection IDs and paths, then exit.")
    args = parser.parse_args()

    try:
        if args.list_collections:
            for cid, path in get_collections(args.zotero_base_path):
                print(f"{cid:6d}  {path}")
            return 0
        if not args.destination_dir:
            parser.error("--destination-dir is required (or use --list-collections)")
        col_id = find_collection(args.zotero_base_path, args.collection) if args.collection else None
        stats = run_export(args.zotero_base_path, args.destination_dir, col_id, args.dry_run, logger=print)
        return 1 if stats["missing"] else 0
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
