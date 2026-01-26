# Zotero Exporter

**Minimalist PDF exporter for Zotero.** 

A lightweight tool that exports your Zotero library or specific collections to a local directory while perfectly preserving your folder hierarchy.

### ✨ Features
- **Modern GUI**: Ultra-compact, fast-loading, minimalist interface.
- **Smart Filtering**: Choose specific collections; empty "ghost" folders are hidden.
- **Self-Contained**: App branding and icon are embedded directly in the script.
- **Hierarchy Preservation**: Rebuilds your Zotero collection structure on your disk.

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
python3 zotero_exporter.py --zotero-base-path "~/Zotero" --destination-dir "output"
```

---

### 📜 Credits & Acknowledgments
This project is built upon the excellent work of the Zotero community:

- **Jaime Ruiz Serra**: [Original Script & Discussion](https://forums.zotero.org/discussion/118230/wild-idea-notebooklm-like-search-in-zotero) | [GitHub Gist](https://gist.github.com/RuizSerra/6a657f6f0b2ce1e5d14a74a29fa68b8d)
- **@bacille (BacilleX)**: [Advanced Exporter Logic](https://github.com/BacilleX/Zotero-Library-PDF-exporter)

---
*Developed with the assistance of Antigravity by Google DeepMind.*
