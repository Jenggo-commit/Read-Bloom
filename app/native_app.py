import json
import os
import shutil
import sys
import subprocess
import tempfile
import urllib.request
import urllib.error
from pathlib import Path

import fitz
from PySide6.QtCore import Qt, QSize, QPropertyAnimation, QEasingCurve, QTimer, QVariantAnimation, QThread, Signal
from PySide6.QtGui import QAction, QFont, QIcon, QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication, QDialog, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPushButton, QProgressBar,
    QScrollArea, QSizePolicy, QStackedWidget, QTextBrowser, QVBoxLayout, QWidget, QGraphicsDropShadowEffect, QLineEdit, QTextEdit
)

APP_DATA = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Read Bloom"
LIBRARY_FILE = APP_DATA / "library.json"
SAMPLE_NAME = "white-nights-fyodor-dostoevsky.pdf"
APP_DATA.mkdir(parents=True, exist_ok=True)
APP_VERSION = "0.2.0"
RELEASE_API = "https://api.github.com/repos/Jenggo-commit/Read-Bloom/releases/latest"
def version_tuple(value):
    return tuple(int(part) if part.isdigit() else 0 for part in value.lstrip("v").split(".")[:3])

STYLE = """
QMainWindow, QWidget { background: #f8f4ee; color: #29243c; font-family: "Avenir Next", "Segoe UI", sans-serif; }
QLabel { color: #1d1d1f; }
#Sidebar { background: #f0e8dc; border: 1px solid #e9dfd2; border-radius: 18px; }
#Sidebar QLabel { color: #1d1d1f; }
#Brand { font-size: 19px; font-weight: 700; padding: 8px 4px 26px; }
#BrandMark { color: #0b6b28; }
.SideButton { text-align: left; border: 0; border-radius: 11px; padding: 12px; color: #81766f; background: transparent; font-size: 13px; }
.SideButton:hover, .SideButton[active="true"] { color: #b96556; background: #eadbd5; }
#MainTitle { font-family: "Baskerville", Georgia, serif; font-size: 34px; font-weight: 700; letter-spacing: -1.2px; }
.Eyebrow { color: #b96556; font-size: 10px; font-weight: 700; letter-spacing: 1.8px; }
.Muted { color: #8d8178; }
.Primary { color: white; background: #b96556; border: 0; border-radius: 7px; padding: 12px 18px; font-weight: 700; }
.Primary:hover { background: #a45245; }
#BookCard { background: #ffffff; border: 1px solid #e7ece8; border-radius: 16px; }
#BookCard:hover { background: #ffffff; border: 1px solid #b9d9c0; }
#Cover { border-radius: 0px; min-height: 190px; padding: 0px; font-family: "Baskerville", Georgia, serif; font-size: 21px; font-weight: 700; }
.ToolbarButton { border: 1px solid #e1d5c8; border-radius: 9px; padding: 7px 11px; background: #fffdf9; color: #b56455; font-weight: 700; }
.ToolbarButton:hover { background: #b56455; color: white; }
QLineEdit { background: #ffffff; border: 1px solid #d7ded8; border-radius: 22px; padding: 10px 16px; color: #26342d; selection-background-color: #cce8d2; }
QLineEdit:focus { border: 1px solid #72ae7f; }
.CardAction { border: 0; border-radius: 8px; padding: 6px 8px; background: transparent; color: #6d7d73; font-size: 11px; }
.CardAction:hover { background: #f3ece3; color: #b96556; }
#ReaderPage { background: #eef7f1; }
#ReaderCanvas { background: #eee4d8; border: 0; border-radius: 18px; }
#PageFrame { background: #fffdf9; border: 1px solid #e5d8ca; border-radius: 4px; }
QScrollBar:vertical { width: 8px; background: transparent; }
QScrollBar::handle:vertical { background: #c5bde2; border-radius: 4px; }
"""

def load_library():
    try: return json.loads(LIBRARY_FILE.read_text(encoding="utf-8"))
    except Exception: return []

def save_library(books): LIBRARY_FILE.write_text(json.dumps(books, indent=2), encoding="utf-8")

def bundled_sample_path():
    bundle_root = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    return bundle_root / "assets" / "books" / SAMPLE_NAME

def sample_book():
    sample_dir = APP_DATA / "samples"; sample_dir.mkdir(parents=True, exist_ok=True)
    destination = sample_dir / SAMPLE_NAME
    if not destination.exists() and bundled_sample_path().exists(): shutil.copy2(bundled_sample_path(), destination)
    pdf = fitz.open(str(destination)); page_count=len(pdf); pdf.close()
    return {"id":"sample-white-nights","title":"White Nights","author":"Fyodor Dostoevsky","source":str(destination),"pages":page_count,"progress":0,"color":"#c9bdf2","category":"Classic","description":"A tender, dreamlike story of loneliness, chance, and a few unforgettable summer nights.","sample":True}

class BookCard(QFrame):
    def __init__(self, book, open_callback, favorite_callback, note_callback):
        super().__init__(); self.setObjectName("BookCard"); self.setCursor(Qt.PointingHandCursor); self.setMinimumWidth(390); self.setMinimumHeight(154); self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
        self.shadow=QGraphicsDropShadowEffect(self); self.shadow.setBlurRadius(5); self.shadow.setOffset(0,2); self.shadow.setColor(Qt.black); self.setGraphicsEffect(self.shadow)
        layout = QHBoxLayout(self); layout.setContentsMargins(12, 12, 16, 12); layout.setSpacing(16)
        cover = QLabel(); cover.setObjectName("Cover"); cover.setWordWrap(True); cover.setAlignment(Qt.AlignCenter); cover.setFixedSize(98,130); self.cover=cover
        cover.setStyleSheet("background:#e5f1e8; color:#163d24; border-radius:10px;")
        try:
            pdf=fitz.open(book["source"]); pix=pdf[0].get_pixmap(matrix=fitz.Matrix(.45,.45),alpha=False); image=QImage(pix.samples,pix.width,pix.height,pix.stride,QImage.Format_RGB888).copy(); cover.setPixmap(QPixmap.fromImage(image).scaled(92,124,Qt.KeepAspectRatio,Qt.SmoothTransformation)); cover.setAlignment(Qt.AlignCenter); pdf.close()
        except Exception: cover.setText(book["title"])
        layout.addWidget(cover)
        details=QVBoxLayout(); details.setSpacing(5)
        title = QLabel(book["title"]); title.setStyleSheet("font-size:15px;font-weight:700;background:transparent;color:#17251d;"); title.setWordWrap(True); details.addWidget(title)
        category=QLabel(book.get("category","Novel")); category.setStyleSheet("font-size:11px;color:#0b6b28;background:transparent;"); details.addWidget(category)
        description=QLabel(book.get("description","A quiet place to return to a good story.")); description.setStyleSheet("font-size:11px;color:#7a847d;background:transparent;"); description.setWordWrap(True); details.addWidget(description,1)
        author = QLabel(book.get("author","Personal library")); author.setStyleSheet("font-size:11px;color:#857a70;background:transparent;"); details.addWidget(author)
        progress=QProgressBar(); progress.setRange(0,100); progress.setValue(int(book.get("progress",0))); progress.setTextVisible(False); progress.setFixedHeight(4); progress.setStyleSheet("QProgressBar{background:#f1ebe4;border:0;border-radius:2px;} QProgressBar::chunk{background:#b96556;border-radius:2px;}"); details.addWidget(progress)
        meta = QLabel(f"{book['pages']} pages  ·  {book.get('progress', 0)}% read"); meta.setProperty("class", "Muted"); meta.setStyleSheet("color:#86868b;background:transparent;font-size:11px;"); details.addWidget(meta)
        actions=QHBoxLayout(); fav=QPushButton("★ Favorite" if book.get("favorite") else "☆ Favorite"); fav.setProperty("class","CardAction"); fav.clicked.connect(lambda: favorite_callback(book)); note=QPushButton("Note"); note.setProperty("class","CardAction"); note.clicked.connect(lambda: note_callback(book)); actions.addWidget(fav); actions.addWidget(note); actions.addStretch(); details.addLayout(actions); layout.addLayout(details,1)
        self.mousePressEvent = lambda event: open_callback(book)
    def enterEvent(self, event):
        self.hover_anim=QPropertyAnimation(self.shadow,b"blurRadius",self); self.hover_anim.setDuration(180); self.hover_anim.setStartValue(12); self.hover_anim.setEndValue(25); self.hover_anim.setEasingCurve(QEasingCurve.OutCubic); self.hover_anim.start(); super().enterEvent(event)
    def leaveEvent(self, event):
        self.hover_anim=QPropertyAnimation(self.shadow,b"blurRadius",self); self.hover_anim.setDuration(180); self.hover_anim.setStartValue(25); self.hover_anim.setEndValue(12); self.hover_anim.setEasingCurve(QEasingCurve.OutCubic); self.hover_anim.start(); super().leaveEvent(event)

class SmoothSideButton(QPushButton):
    def __init__(self, text):
        super().__init__(text); self.setProperty("class","SideButton"); self._hover=0.0
        self.anim=QVariantAnimation(self); self.anim.setDuration(180); self.anim.setEasingCurve(QEasingCurve.OutCubic); self.anim.valueChanged.connect(self.paint_hover)
    def paint_hover(self, value):
        self._hover=float(value); self.setStyleSheet(f"background:rgba(235,247,238,{self._hover}); color:#0b6b28;")
    def enterEvent(self, event): self.anim.stop(); self.anim.setStartValue(self._hover); self.anim.setEndValue(1.0); self.anim.start(); super().enterEvent(event)
    def leaveEvent(self, event):
        if not self.property("active"): self.anim.stop(); self.anim.setStartValue(self._hover); self.anim.setEndValue(0.0); self.anim.start()
        super().leaveEvent(event)

class UpdateWorker(QThread):
    result = Signal(object)
    def __init__(self, download=False, asset_url="", target=None):
        super().__init__(); self.download=download; self.asset_url=asset_url; self.target=target
    def run(self):
        try:
            if not self.download:
                request=urllib.request.Request(RELEASE_API,headers={"User-Agent":"Read-Bloom-Updater"})
                with urllib.request.urlopen(request,timeout=8) as response: data=json.loads(response.read().decode("utf-8"))
                latest=data.get("tag_name","").lstrip("v")
                self.result.emit({"available":bool(latest and version_tuple(latest)>version_tuple(APP_VERSION)),"version":latest,"url":next((a.get("browser_download_url") for a in data.get("assets",[]) if a.get("name")=="ReadBloom-Desktop.exe"),"")})
            else:
                with urllib.request.urlopen(self.asset_url,timeout=30) as response, open(self.target,"wb") as output:
                    while True:
                        block=response.read(1024*1024)
                        if not block: break
                        output.write(block)
                self.result.emit({"downloaded":True,"target":str(self.target)})
        except Exception as exc: self.result.emit({"error":str(exc)})

class ReaderPage(QWidget):
    def __init__(self, back_callback):
        super().__init__(); self.setObjectName("ReaderPage"); self.back = back_callback
        root = QVBoxLayout(self); root.setContentsMargins(28, 20, 28, 20); root.setSpacing(12)
        top = QHBoxLayout(); back = QPushButton("←  Library"); back.setProperty("class", "SideButton"); back.clicked.connect(back_callback); top.addWidget(back); top.addStretch(); self.page_label = QLabel(); self.page_label.setProperty("class", "Muted"); top.addWidget(self.page_label); fit=QPushButton("Fit"); reset=QPushButton("100%"); minus=QPushButton("−"); plus=QPushButton("+"); theme=QPushButton("◐");
        for button in (fit,reset,minus,plus,theme): button.setProperty("class","ToolbarButton"); top.addWidget(button)
        fit.clicked.connect(lambda:self.set_zoom(self.fit_zoom)); reset.clicked.connect(lambda:self.set_zoom(1.0)); minus.clicked.connect(lambda: self.set_zoom(self.zoom-.1)); plus.clicked.connect(lambda: self.set_zoom(self.zoom+.1)); theme.clicked.connect(self.toggle_theme); root.addLayout(top)
        self.title = QLabel(); self.title.setObjectName("MainTitle"); root.addWidget(self.title)
        self.author = QLabel(); self.author.setProperty("class", "Muted"); root.addWidget(self.author)
        tools=QHBoxLayout(); self.auto_button=QPushButton("▶  Auto-scroll"); self.auto_button.setProperty("class","ToolbarButton"); self.auto_button.clicked.connect(self.toggle_auto_scroll); tools.addWidget(self.auto_button); highlight=QPushButton("✦  Highlight page"); highlight.setProperty("class","ToolbarButton"); highlight.clicked.connect(self.highlight_current_page); tools.addWidget(highlight); bookmark=QPushButton("☆  Bookmark"); bookmark.setProperty("class","ToolbarButton"); bookmark.clicked.connect(self.bookmark_page); tools.addWidget(bookmark); tools.addStretch(); root.addLayout(tools)
        self.canvas = QScrollArea(); self.canvas.setObjectName("ReaderCanvas"); self.canvas.setWidgetResizable(True); self.zoom=1.0; self.fit_zoom=1.0; self.dark_mode=False; self.current_source=None; self.current_book=None; self.auto_timer=QTimer(self); self.auto_timer.setInterval(45); self.auto_timer.timeout.connect(self.auto_scroll_step); self.lazy_timer=QTimer(self); self.lazy_timer.setSingleShot(True); self.lazy_timer.timeout.connect(self.load_visible_pages); self.page_column=QWidget(); self.page_layout=QVBoxLayout(self.page_column); self.page_layout.setContentsMargins(20,20,20,20); self.page_layout.setSpacing(20); self.page_layout.setAlignment(Qt.AlignHCenter); self.canvas.setWidget(self.page_column); self.canvas.verticalScrollBar().valueChanged.connect(lambda _: self.lazy_timer.start(30)); root.addWidget(self.canvas, 1)
    def toggle_auto_scroll(self):
        if self.auto_timer.isActive(): self.auto_timer.stop(); self.auto_button.setText("▶  Auto-scroll")
        else: self.auto_timer.start(); self.auto_button.setText("Ⅱ  Pause scroll")
    def auto_scroll_step(self):
        bar=self.canvas.verticalScrollBar(); bar.setValue(min(bar.maximum(),bar.value()+1))
        if bar.value() >= bar.maximum(): self.auto_timer.stop(); self.auto_button.setText("▶  Auto-scroll")
    def current_page_number(self):
        center=self.canvas.viewport().rect().center(); point=self.canvas.mapTo(self.page_column,center); nearest=1
        for label in self.page_column.findChildren(QLabel):
            if hasattr(label,'_page_number') and label.geometry().top() <= point.y(): nearest=label._page_number+1
        return nearest
    def highlight_current_page(self):
        if self.current_book:
            pages=self.current_book.setdefault("highlights",[]); number=self.current_page_number()
            if number not in pages: pages.append(number)
            self.title.setToolTip(f"Highlighted page {number}")
    def bookmark_page(self):
        if self.current_book: self.current_book["bookmark"]=self.current_page_number(); self.title.setToolTip(f"Bookmarked page {self.current_book['bookmark']}")
    def set_zoom(self, value):
        self.zoom=max(.6,min(2.4,value));
        if not self.current_source: return
        self.build_page_placeholders(); self.load_visible_pages()
    def render_label(self,pdf,label,page_number):
        page=pdf[page_number]; pix=page.get_pixmap(matrix=fitz.Matrix(1.15*self.zoom,1.15*self.zoom),alpha=False); image=QImage(pix.samples,pix.width,pix.height,pix.stride,QImage.Format_RGB888).copy(); rendered=QPixmap.fromImage(image); label.setPixmap(rendered); label.setFixedSize(rendered.size()); label._loaded=True
    def build_page_placeholders(self):
        if not self.current_source: return
        pdf=fitz.open(self.current_source)
        while self.page_layout.count(): self.page_layout.takeAt(0).widget().deleteLater()
        for number,page in enumerate(pdf):
            label=QLabel(); label.setObjectName("PageFrame"); label.setAlignment(Qt.AlignCenter); label._page_number=number; label._loaded=False
            rect=page.rect; label.setFixedSize(max(420,int(rect.width*1.15*self.zoom)),max(560,int(rect.height*1.15*self.zoom))); label.setText("Loading page…"); self.page_layout.addWidget(label,0,Qt.AlignHCenter)
        pdf.close()
    def load_visible_pages(self):
        if not self.current_source: return
        viewport=self.canvas.viewport().rect(); pdf=fitz.open(self.current_source)
        for label in self.page_column.findChildren(QLabel):
            if not hasattr(label,'_page_number'): continue
            local=self.canvas.mapFrom(self.page_column,label.pos()); near=local.y() < viewport.bottom()+900 and local.y()+label.height() > viewport.top()-900
            if near and not getattr(label,'_loaded',False): self.render_label(pdf,label,label._page_number)
            elif not near and getattr(label,'_loaded',False): label.clear(); label.setText("Scroll to render"); label._loaded=False
        pdf.close()
    def toggle_theme(self):
        self.dark_mode=not self.dark_mode; self.canvas.setStyleSheet("background:#202124;" if self.dark_mode else "background:#e8e8ed;")
    def open_book(self, book):
        self.current_book=book; self.title.setText(book["title"]); self.author.setText(f"{book['pages']} pages · Original page layout preserved"); self.page_label.setText(f"{book['pages']} pages"); self.current_source=book["source"]; self.fit_zoom=max(.75,min(1.25,((self.canvas.viewport().width()-80)/700)))
        while self.page_layout.count(): self.page_layout.takeAt(0).widget().deleteLater()
        try:
            self.build_page_placeholders(); self.load_visible_pages()
        except Exception as exc:
            error=QLabel(f"Could not render this PDF page-by-page:\n{exc}"); error.setWordWrap(True); self.page_layout.addWidget(error)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("Read Bloom"); self.resize(1180, 760); self.books = load_library(); self.seed_sample(); self.books=[{k:v for k,v in book.items() if k!="pages_data"} for book in self.books]; save_library(self.books); self.section="library"; self.search_text=""; self.stack = QStackedWidget(); self.setCentralWidget(self.stack)
        self.library_page = QWidget(); self.reader_page = ReaderPage(lambda: self.stack.setCurrentWidget(self.library_page)); self.stack.addWidget(self.library_page); self.stack.addWidget(self.reader_page)
        self.category_filter=""; self.build_library(); self.setStyleSheet(STYLE); QTimer.singleShot(1400,self.check_for_updates)
    def seed_sample(self):
        if not any(book.get("id")=="sample-white-nights" for book in self.books):
            self.books.insert(0, sample_book()); save_library(self.books)
    def build_library(self):
        outer = QHBoxLayout(self.library_page); outer.setContentsMargins(22,22,22,22); outer.setSpacing(24)
        sidebar = QFrame(); sidebar.setObjectName("Sidebar"); sidebar.setFixedWidth(190); sl = QVBoxLayout(sidebar); sl.setContentsMargins(18,24,18,20)
        brand = QLabel('<span id="BrandMark">✦</span> Read Bloom'); brand.setObjectName("Brand"); sl.addWidget(brand)
        for label,section in [("⌂  Home","library"),("▣  Library","library"),("☆  Favorites","favorites"),("✎  Notes","notes"),("✦  Highlights","highlights"),("⚙  Settings","settings")]:
            b=SmoothSideButton(label); b.setProperty("active", section=="library"); b.clicked.connect(lambda checked=False,s=section:self.set_section(s)); sl.addWidget(b)
        sl.addStretch(); profile=QLabel("●  Reader\n    Local library"); profile.setStyleSheet("background:#e9f6ec;border:1px solid #b8d6be;border-radius:18px;padding:10px;color:#0b6b28;"); sl.addWidget(profile); outer.addWidget(sidebar)
        content = QWidget(); content.setStyleSheet("background:#f8f4ee;"); cl=QVBoxLayout(content); cl.setContentsMargins(28,20,28,20); cl.setSpacing(18)
        top=QHBoxLayout(); labels=QVBoxLayout(); e=QLabel("YOUR LIBRARY"); e.setProperty("class","Eyebrow"); labels.addWidget(e); h=QLabel("Your reading room"); h.setObjectName("MainTitle"); labels.addWidget(h); sub=QLabel("A little space for your favorite stories."); sub.setProperty("class","Muted"); labels.addWidget(sub); top.addLayout(labels); top.addStretch(); self.search=QLineEdit(); self.search.setPlaceholderText("Search books or authors"); self.search.setFixedWidth(360); self.search.textChanged.connect(self.set_search); top.addWidget(self.search); filter_button=QPushButton("All categories ⌄"); filter_button.setProperty("class","ToolbarButton"); filter_button.clicked.connect(self.cycle_category); self.filter_button=filter_button; top.addWidget(filter_button); imp=QPushButton("Import PDF  +"); imp.setProperty("class","Primary"); imp.clicked.connect(self.import_pdf); top.addWidget(imp); cl.addLayout(top)
        self.continue_label=QLabel("CONTINUE READING"); self.continue_label.setProperty("class","Eyebrow"); cl.addWidget(self.continue_label)
        self.grid=QGridLayout(); self.grid.setSpacing(18); self.grid.setAlignment(Qt.AlignLeft|Qt.AlignTop); cl.addLayout(self.grid); cl.addStretch(); outer.addWidget(content,1); self.render_books()
    def render_books(self):
        while self.grid.count(): self.grid.takeAt(0).widget().deleteLater()
        if not self.books:
            empty=QLabel("Your library is waiting.\nImport a PDF to begin reading."); empty.setProperty("class","Muted"); empty.setAlignment(Qt.AlignCenter); self.grid.addWidget(empty,0,0,1,3); return
        visible=[]; seen=set()
        for b in self.books:
            key=b["title"].lower().replace("-", " ").strip()
            searchable=(b["title"]+" "+b.get("author","")).lower()
            if key not in seen and self.matches_section(b) and self.search_text in searchable and (not self.category_filter or b.get("category","Novel")==self.category_filter): visible.append(b); seen.add(key)
        if not visible:
            empty=QLabel("Nothing here yet. Try another search or import a book."); empty.setProperty("class","Muted"); empty.setAlignment(Qt.AlignCenter); self.grid.addWidget(empty,0,0,1,3); return
        for i,book in enumerate(visible): self.grid.addWidget(BookCard(book,self.open_book,self.toggle_favorite,self.edit_note), i//2, i%2)
    def matches_section(self, book):
        return self.section=="library" or (self.section=="favorites" and book.get("favorite")) or (self.section=="notes" and book.get("note")) or (self.section=="highlights" and book.get("highlights"))
    def cycle_category(self):
        categories=["All categories"]+sorted({b.get("category","Novel") for b in self.books}); current=self.filter_button.text().replace("⌄","").strip(); next_category=categories[(categories.index(current)+1)%len(categories)] if current in categories else categories[0]; self.filter_button.setText(next_category+" ⌄"); self.category_filter="" if next_category=="All categories" else next_category; self.render_books()
    def set_section(self, section):
        if section=="settings": self.open_settings(); return
        self.section=section; self.render_books()
        for button in self.library_page.findChildren(QPushButton):
            if button.property("class")=="SideButton": button.setProperty("active", self.section_label(button.text())==section); button.style().unpolish(button); button.style().polish(button)
    def section_label(self, text):
        if "Favorite" in text: return "favorites"
        if "Note" in text: return "notes"
        if "Highlight" in text: return "highlights"
        return "library"
    def open_settings(self):
        dialog=QDialog(self); dialog.setWindowTitle("Read Bloom Settings"); dialog.resize(430,300); layout=QVBoxLayout(dialog)
        heading=QLabel("Reading preferences"); heading.setObjectName("MainTitle"); layout.addWidget(heading)
        info=QLabel("Choose how your books feel while you read."); info.setProperty("class","Muted"); layout.addWidget(info)
        for label in ("Keep books on this device", "Use smooth page rendering", "Remember reading position"):
            check=QPushButton("✓  "+label); check.setCheckable(True); check.setChecked(True); check.setProperty("class","ToolbarButton"); layout.addWidget(check)
        update=QPushButton(f"Check for updates  ·  v{APP_VERSION}"); update.setProperty("class","ToolbarButton"); update.clicked.connect(self.check_for_updates); layout.addWidget(update)
        close=QPushButton("Done"); close.setProperty("class","Primary"); close.clicked.connect(dialog.accept); layout.addWidget(close); dialog.exec()
    def check_for_updates(self):
        self.update_worker=UpdateWorker(); self.update_worker.result.connect(self.handle_update_check); self.update_worker.start()
    def handle_update_check(self, result):
        if result.get("error"): return
        if not result.get("available"):
            return
        if not result.get("url"):
            QMessageBox.information(self,"Update unavailable",f"Read Bloom v{result['version']} is available, but no Windows asset was found yet."); return
        answer=QMessageBox.question(self,"Update available",f"Read Bloom v{result['version']} is ready. Download and restart now?\n\nYour local books, notes, and settings will stay on this device.",QMessageBox.Yes|QMessageBox.No)
        if answer==QMessageBox.Yes:
            self.update_download=UpdateWorker(True,result["url"],Path(tempfile.gettempdir())/"ReadBloom-Desktop.new.exe"); self.update_download.result.connect(self.finish_update); self.update_download.start()
    def finish_update(self, result):
        if result.get("error"):
            QMessageBox.warning(self,"Update failed",result["error"]); return
        if not result.get("downloaded"): return
        executable=Path(sys.executable)
        if not getattr(sys,"frozen",False):
            QMessageBox.information(self,"Update downloaded","The update was downloaded. It will apply when running the packaged .exe."); return
        script=Path(tempfile.gettempdir())/"read_bloom_update.cmd"
        script.write_text(f'@echo off\r\ntimeout /t 2 /nobreak >nul\r\nmove /y "{result["target"]}" "{executable}"\r\nstart "" "{executable}"\r\ndel "%~f0"\r\n',encoding="utf-8")
        subprocess.Popen(["cmd","/c",str(script)],creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)); QApplication.quit()
    def set_search(self, value): self.search_text=value.lower().strip(); self.render_books()
    def toggle_favorite(self, book): book["favorite"]=not book.get("favorite",False); save_library(self.books); self.render_books()
    def edit_note(self, book):
        dialog=QDialog(self); dialog.setWindowTitle(f"Note for {book['title']}"); dialog.resize(460,260); layout=QVBoxLayout(dialog); edit=QTextEdit(); edit.setPlainText(book.get("note","")); edit.setPlaceholderText("Write a note about this book..."); layout.addWidget(edit); save=QPushButton("Save note"); save.setProperty("class","Primary"); save.clicked.connect(lambda:(book.__setitem__("note",edit.toPlainText().strip()),save_library(self.books),dialog.accept(),self.render_books())); layout.addWidget(save); dialog.exec()
    def import_pdf(self):
        path,_=QFileDialog.getOpenFileName(self,"Import a PDF",str(Path.home()),"PDF files (*.pdf)")
        if not path:return
        try:
            pdf=fitz.open(path); pages=[]
            for i in range(len(pdf)):
                text=pdf[i].get_text("text").strip(); paragraphs=[p.strip() for p in text.split("\n\n") if p.strip()]
                pages.append({"number":i+1,"paragraphs":paragraphs or ["This page has no selectable text. OCR support is coming soon."]})
            book={"title":Path(path).stem.replace("_"," ").title(),"source":path,"pages":len(pages),"progress":0,"pages_data":pages,"color":["#c9bdf2","#b7d0b9","#e7c68f","#d8c3b3"][len(self.books)%4],"category":"Imported","description":"A new addition to your personal reading room."}
            self.books.append(book); save_library(self.books); self.render_books(); self.open_book(book)
        except Exception as exc: QMessageBox.critical(self,"Could not open PDF",str(exc))
    def open_book(self, book): self.reader_page.open_book(book); self.stack.setCurrentWidget(self.reader_page)

if __name__ == "__main__":
    app=QApplication(sys.argv); app.setApplicationName("Read Bloom"); app.setStyle("Fusion"); window=MainWindow(); window.show(); sys.exit(app.exec())
