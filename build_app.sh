#!/bin/bash

# Zotero Exporter macOS App Builer
# This script bundles the Python tool into a standalone .app

echo "🚀 Starting build process..."

# 1. Check/Install dependencies
if ! command -v pyinstaller &> /dev/null; then
    echo "📦 Installing PyInstaller..."
    pip install pyinstaller
fi

if ! pip show customtkinter &> /dev/null; then
    echo "📦 Installing CustomTkinter..."
    pip install customtkinter
fi

# 2. Cleanup old builds
echo "🧹 Cleaning old build files..."
rm -rf build dist

# 3. Handle Icon (Native macOS .icns)
echo "🎨 Preparing app icon..."
# Create a temporary python script to extract the logo
python3 -c "import base64; from gui import ICON_DATA; open('app_icon_raw.png', 'wb').write(base64.b64decode(ICON_DATA))"

# Standard macOS ritual to create a .icns folder
mkdir -p ZoteroExporter.iconset
sips -z 16 16   app_icon_raw.png --out ZoteroExporter.iconset/icon_16x16.png &> /dev/null
sips -z 32 32   app_icon_raw.png --out ZoteroExporter.iconset/icon_16x16@2x.png &> /dev/null
sips -z 32 32   app_icon_raw.png --out ZoteroExporter.iconset/icon_32x32.png &> /dev/null
sips -z 64 64   app_icon_raw.png --out ZoteroExporter.iconset/icon_32x32@2x.png &> /dev/null
sips -z 128 128 app_icon_raw.png --out ZoteroExporter.iconset/icon_128x128.png &> /dev/null
sips -z 256 256 app_icon_raw.png --out ZoteroExporter.iconset/icon_128x128@2x.png &> /dev/null
iconutil -c icns ZoteroExporter.iconset
rm -rf ZoteroExporter.iconset app_icon_raw.png

# 4. Create the App
echo "🏗️  Building .app bundle..."
# Note: --onedir is much faster on macOS as it avoids the extraction delay
pyinstaller --noconfirm --onedir --windowed \
    --name "Zotero Exporter" \
    --icon "ZoteroExporter.icns" \
    --collect-all customtkinter \
    --add-data "zotero_exporter.py:." \
    --clean \
    gui.py

# Cleanup icon file
rm ZoteroExporter.icns

echo "--------------------------------------------------"
echo "✅ Build Complete!"
echo "📍 Your app is located in: $(pwd)/dist/Zotero Exporter.app"
echo "💡 You can now drag this to your /Applications folder."
echo "--------------------------------------------------"
