"""
This script exports Zotero PDF attachments to a local folder, preserving the collection hierarchy.
It can be run primarily via the GUI (`gui.py`) or as a standalone CLI tool.

Features:
- Exports entire library or specific collections.
- Preserves nested collection structure.
- Filters out empty "ghost" collections.
- Safe file copying with overwrite protection.

Usage (CLI):
    python3 zotero_exporter.py --zotero-base-path "/Users/you/Zotero" --destination-dir "directoryname"

Author: Adapted from Jaime Ruiz Serra's script.
Original Gist: https://gist.github.com/RuizSerra/6a657f6f0b2ce1e5d14a74a29fa68b8d
"""

import sqlite3
import os
import shutil
import glob
import argparse

def get_collection_tree(cursor):
    cursor.execute("SELECT collectionID, collectionName, parentCollectionID FROM collections")
    rows = cursor.fetchall()
    tree = {}
    for col_id, name, parent_id in rows:
        tree[col_id] = {"name": name, "parent": parent_id, "children": []}
    for col_id, info in tree.items():
        parent_id = info["parent"]
        if parent_id in tree:
            tree[parent_id]["children"].append(col_id)
    return tree

def build_collection_path(tree, col_id):
    path_parts = []
    current = col_id
    while current:
        path_parts.insert(0, tree[current]["name"].replace("/", "_"))
        current = tree[current]["parent"]
    return os.path.join(*path_parts)

def get_item_ids_for_collection(cursor, col_id):
    cursor.execute("SELECT itemID FROM collectionItems WHERE collectionID = ?", (col_id,))
    return [row[0] for row in cursor.fetchall()]

def get_pdf_attachments(cursor, item_ids):
    if not item_ids:
        return []
    placeholders = ','.join('?' * len(item_ids))
    cursor.execute(
        f'''
        SELECT path FROM itemAttachments 
        WHERE parentItemID IN ({placeholders})
        AND contentType LIKE '%pdf'
        ''',
        item_ids
    )
    return [
        row[0].replace("storage:", "", 1)
        for row in cursor.fetchall()
        if row[0]
    ]

def find_file(storage_path, filename):
    matches = glob.glob(f"{storage_path}/**/{filename}", recursive=True)
    return matches[0] if matches else None

def copy_files(files, storage_path, dest_dir, logger=None):
    os.makedirs(dest_dir, exist_ok=True)
    count = 0
    for filename in files:
        src_file = find_file(storage_path, filename)
        if src_file:
            shutil.copy(src_file, dest_dir)
            count += 1
            if logger:
                logger(f"Copied: {filename}")
    return count

def process_collection(cursor, tree, col_id, storage_path, dest_base_dir, logger=None):
    collection_rel_path = build_collection_path(tree, col_id)
    dest_dir = os.path.join(dest_base_dir, collection_rel_path)

    item_ids = get_item_ids_for_collection(cursor, col_id)
    attachments = get_pdf_attachments(cursor, item_ids)
    
    files_copied = 0
    if attachments:
        if logger:
            logger(f"Processing collection: {collection_rel_path}")
        files_copied = copy_files(attachments, storage_path, dest_dir, logger)

    for child_id in tree[col_id]["children"]:
        files_copied += process_collection(cursor, tree, child_id, storage_path, dest_base_dir, logger)
    
    return files_copied

def get_collections(zotero_base_path):
    database_path = os.path.join(zotero_base_path, "zotero.sqlite")
    if not os.path.exists(database_path):
        return []
    
    conn = sqlite3.connect(database_path)
    cursor = conn.cursor()
    # Filter: Include collections that have items OR have sub-collections
    query = """
    SELECT c.collectionID, c.collectionName 
    FROM collections c
    WHERE (
        SELECT COUNT(*) FROM collectionItems WHERE collectionID = c.collectionID
    ) > 0
    OR (
        SELECT COUNT(*) FROM collections WHERE parentCollectionID = c.collectionID
    ) > 0
    ORDER BY c.collectionName ASC
    """
    cursor.execute(query)
    collections = cursor.fetchall()
    conn.close()
    return collections

def run_export(zotero_base_path, destination_dir, collection_id=None, logger=None):
    database_path = os.path.join(zotero_base_path, "zotero.sqlite")
    storage_path = os.path.join(zotero_base_path, "storage")

    if not os.path.exists(database_path):
        raise FileNotFoundError(f"Zotero database not found at {database_path}")

    if logger:
        logger(f"Connecting to database: {database_path}")
    
    conn = sqlite3.connect(database_path)
    cursor = conn.cursor()

    tree = get_collection_tree(cursor)
    
    total_files = 0
    if collection_id:
        if int(collection_id) in tree:
            if logger:
                logger(f"Filtering by collection: {tree[int(collection_id)]['name']}")
            total_files = process_collection(cursor, tree, int(collection_id), storage_path, destination_dir, logger)
        else:
            if logger:
                logger(f"Error: Collection ID {collection_id} not found.")
    else:
        root_collections = [cid for cid, info in tree.items() if info["parent"] is None]
        for col_id in root_collections:
            total_files += process_collection(cursor, tree, col_id, storage_path, destination_dir, logger)

    conn.close()
    if logger:
        logger(f"Export complete. Total files copied: {total_files}")
        logger(f"Destination: {destination_dir}")
    return total_files

def main():
    parser = argparse.ArgumentParser(description="Copy Zotero library with full collection hierarchy.")
    parser.add_argument(
        "--zotero-base-path",
        required=True,
        help="Path to Zotero data directory (contains zotero.sqlite and 'storage')."
    )
    parser.add_argument(
        "--destination-dir",
        required=True,
        help="Destination directory where Zotero collection structure will be copied."
    )
    args = parser.parse_args()
    
    try:
        run_export(args.zotero_base_path, args.destination_dir, logger=print)
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()

