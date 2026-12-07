"""Tests for zotero_exporter on a small synthetic Zotero data directory.

Run: python3 -m unittest discover -s tests
"""
import os
import sqlite3
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import zotero_exporter as zx  # noqa: E402

SCHEMA = """
CREATE TABLE items (itemID INTEGER PRIMARY KEY, key TEXT NOT NULL);
CREATE TABLE itemAttachments (itemID INTEGER PRIMARY KEY, parentItemID INT, linkMode INT, contentType TEXT, path TEXT);
CREATE TABLE collections (collectionID INTEGER PRIMARY KEY, collectionName TEXT NOT NULL, parentCollectionID INT);
CREATE TABLE collectionItems (collectionID INT NOT NULL, itemID INT NOT NULL, PRIMARY KEY (collectionID, itemID));
CREATE TABLE deletedItems (itemID INTEGER PRIMARY KEY);
CREATE TABLE deletedCollections (collectionID INTEGER PRIMARY KEY);
"""


class Library:
    """A Zotero data directory with only the tables the exporter reads."""

    def __init__(self, root):
        self.root = root
        os.makedirs(root)
        self.conn = sqlite3.connect(os.path.join(root, "zotero.sqlite"))
        self.conn.executescript(SCHEMA)
        self.next_id = 1

    def collection(self, cid, name, parent=None):
        self.conn.execute("INSERT INTO collections VALUES (?,?,?)", (cid, name, parent))
        return cid

    def item(self, key, collections=()):
        iid = self.next_id
        self.next_id += 1
        self.conn.execute("INSERT INTO items VALUES (?,?)", (iid, key))
        for c in collections:
            self.conn.execute("INSERT INTO collectionItems VALUES (?,?)", (c, iid))
        return iid

    def pdf(self, key, name, content, parent=None, collections=(), stored=True):
        iid = self.item(key, collections)
        path = f"storage:{name}"
        if stored:
            os.makedirs(os.path.join(self.root, "storage", key), exist_ok=True)
            with open(os.path.join(self.root, "storage", key, name), "w") as f:
                f.write(content)
        self.conn.execute("INSERT INTO itemAttachments VALUES (?,?,?,?,?)", (iid, parent, 0, "application/pdf", path))
        return iid

    def trash(self, iid):
        self.conn.execute("INSERT INTO deletedItems VALUES (?)", (iid,))

    def save(self):
        self.conn.commit()


def read(path):
    with open(path) as f:
        return f.read()


class ExporterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.lib = Library(os.path.join(self.tmp.name, "Zotero"))
        self.out = os.path.join(self.tmp.name, "out")

    def tearDown(self):
        self.lib.conn.close()
        self.tmp.cleanup()

    def export(self, **kw):
        self.lib.save()
        return zx.run_export(self.lib.root, self.out, **kw)

    def test_same_name_takes_each_attachments_own_file(self):
        papers = self.lib.collection(1, "Papers")
        item = self.lib.item("PARENT01", [papers])
        self.lib.pdf("AAAAAAAA", "Solanki 2020.pdf", "preprint", parent=item)
        self.lib.pdf("BBBBBBBB", "Solanki 2020.pdf", "published", parent=item)
        stats = self.export()
        self.assertEqual(stats["copied"], 2)
        self.assertEqual(read(os.path.join(self.out, "Papers", "Solanki 2020.pdf")), "preprint")
        self.assertEqual(read(os.path.join(self.out, "Papers", "Solanki 2020 (BBBBBBBB).pdf")), "published")

    def test_trash_is_skipped(self):
        papers = self.lib.collection(1, "Papers")
        live = self.lib.item("LIVE0001", [papers])
        gone = self.lib.item("GONE0001", [papers])
        self.lib.pdf("LIVEPDF1", "live.pdf", "x", parent=live)
        self.lib.pdf("GONEPDF1", "gone.pdf", "x", parent=gone)
        trashed_att = self.lib.pdf("TRASHPDF", "trashed-att.pdf", "x", parent=live)
        self.lib.trash(gone)
        self.lib.trash(trashed_att)
        self.export()
        self.assertEqual(sorted(os.listdir(os.path.join(self.out, "Papers"))), ["live.pdf"])

    def test_standalone_pdf_in_collection_is_exported(self):
        papers = self.lib.collection(1, "Papers")
        self.lib.pdf("LOOSE001", "loose.pdf", "x", collections=[papers])
        self.export()
        self.assertTrue(os.path.exists(os.path.join(self.out, "Papers", "loose.pdf")))

    def test_hierarchy_and_single_collection(self):
        top = self.lib.collection(1, "Top")
        sub = self.lib.collection(2, "Sub/Part", parent=top)
        other = self.lib.collection(3, "Other")
        self.lib.pdf("SUBPDF01", "a.pdf", "x", parent=self.lib.item("I1", [sub]))
        self.lib.pdf("OTHPDF01", "b.pdf", "x", parent=self.lib.item("I2", [other]))
        self.export(collection_id=top)
        self.assertTrue(os.path.exists(os.path.join(self.out, "Top", "Sub_Part", "a.pdf")))
        self.assertFalse(os.path.exists(os.path.join(self.out, "Other")))

    def test_second_run_copies_nothing_and_update_is_recopied(self):
        papers = self.lib.collection(1, "Papers")
        self.lib.pdf("PDF00001", "a.pdf", "v1", parent=self.lib.item("I1", [papers]))
        self.assertEqual(self.export()["copied"], 1)
        again = self.export()
        self.assertEqual((again["copied"], again["unchanged"]), (0, 1))
        time.sleep(1.1)  # mtimes are compared in whole seconds
        with open(os.path.join(self.lib.root, "storage", "PDF00001", "a.pdf"), "w") as f:
            f.write("version 2")
        self.assertEqual(self.export()["copied"], 1)
        self.assertEqual(read(os.path.join(self.out, "Papers", "a.pdf")), "version 2")

    def test_dry_run_writes_nothing(self):
        papers = self.lib.collection(1, "Papers")
        self.lib.pdf("PDF00001", "a.pdf", "x", parent=self.lib.item("I1", [papers]))
        stats = self.export(dry_run=True)
        self.assertEqual(stats["copied"], 1)
        self.assertFalse(os.path.exists(self.out))

    def test_missing_file_is_counted(self):
        papers = self.lib.collection(1, "Papers")
        self.lib.pdf("NOFILE01", "gone.pdf", "x", parent=self.lib.item("I1", [papers]), stored=False)
        self.assertEqual(self.export()["missing"], 1)

    def test_collections_listed_by_path_and_ghosts_hidden(self):
        top = self.lib.collection(1, "Top")
        self.lib.collection(2, "Empty")
        sub = self.lib.collection(3, "Notes", parent=top)
        self.lib.item("I1", [sub])
        self.lib.save()
        self.assertEqual(zx.get_collections(self.lib.root), [(1, "Top"), (3, os.path.join("Top", "Notes"))])
        self.assertEqual(zx.find_collection(self.lib.root, "Notes"), 3)
        self.assertEqual(zx.find_collection(self.lib.root, os.path.join("Top", "Notes")), 3)

    def test_deleted_collection_not_exported(self):
        dead = self.lib.collection(1, "Dead")
        self.lib.pdf("PDF00001", "a.pdf", "x", parent=self.lib.item("I1", [dead]))
        self.lib.conn.execute("INSERT INTO deletedCollections VALUES (1)")
        self.export()
        self.assertFalse(os.path.exists(os.path.join(self.out, "Dead")))

    def test_database_snapshot_includes_wal(self):
        """Changes still in the -wal file (Zotero open) are seen."""
        self.lib.conn.execute("PRAGMA journal_mode=WAL")
        self.lib.conn.execute("PRAGMA wal_autocheckpoint=0")
        papers = self.lib.collection(1, "Papers")
        self.lib.pdf("PDF00001", "a.pdf", "x", parent=self.lib.item("I1", [papers]))
        self.lib.save()  # committed to the -wal, not checkpointed; connection stays open, as Zotero's does
        self.assertTrue(os.path.getsize(os.path.join(self.lib.root, "zotero.sqlite-wal")) > 0)
        self.assertEqual(zx.run_export(self.lib.root, self.out)["copied"], 1)


if __name__ == "__main__":
    unittest.main()
