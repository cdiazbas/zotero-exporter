# Zotero Exporter

**Minimalist PDF exporter for Zotero.** 

A lightweight tool that exports your Zotero library or specific collections to a local directory while perfectly preserving your folder hierarchy.

### ✨ Features
- **Modern GUI**: Ultra-compact, fast-loading, minimalist interface.
- **Smart Filtering**: Choose specific collections, shown by their full path; empty "ghost" folders are hidden.
- **Hierarchy Preservation**: Rebuilds your Zotero collection structure on your disk.
- **Exact files**: each PDF is taken from its own attachment folder, so two PDFs with the same name (a preprint and the published version) are both exported; the second gets its attachment key in the name.
- **Incremental**: a PDF already exported and unchanged is not copied again.
- **Safe with Zotero open**: reads a snapshot of the database; items in the Trash are skipped.
- **Preview**: see what would be copied, without copying anything.

---

### 🚀 Quick Start (macOS App)
For the best experience, build the standalone macOS application:

1.  **Build**: Run `./build_app.sh` in the project folder.
2.  **Install**: Drag `Zotero Exporter.app` from the `dist` folder to your `/Applications` directory.
3.  **Run**: Launch it from Applications or Spotlight.

---

### 🛠️ Manual Usage (Python)
If you prefer running the script directly:

**1. Install Dependencies:**
```bash
pip install customtkinter Pillow
```

**2. Launch GUI:**
```bash
python3 gui.py
```

**3. CLI Mode (Backend only):**
```bash
python3 zotero_exporter.py --destination-dir "output"                      # whole library, from ~/Zotero
python3 zotero_exporter.py --list-collections                              # IDs and paths
python3 zotero_exporter.py --destination-dir "output" --collection "Parent/Child" --dry-run
```
`--zotero-base-path` points to another Zotero data directory. The exit code is 1 when a PDF is missing on disk.

**4. Tests:**
```bash
python3 -m unittest discover -s tests
```

---

### 📜 Credits & Acknowledgments
This project is built upon the excellent work of the Zotero community:

- **Jaime Ruiz Serra**: [Original Script & Discussion](https://forums.zotero.org/discussion/118230/wild-idea-notebooklm-like-search-in-zotero) | [GitHub Gist](https://gist.github.com/RuizSerra/6a657f6f0b2ce1e5d14a74a29fa68b8d)
- **@bacille (BacilleX)**: [Advanced Exporter Logic](https://github.com/BacilleX/Zotero-Library-PDF-exporter)

---
