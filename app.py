"""dusky - see which folders and files use your disk space, with percent bars and drill-down."""
import heapq
import json
import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, ttk

APP = "dusky"
KEEP_FILES = 300


def config_dir():
    """Return (and create) the per-user config directory for this app."""
    if os.name == "nt":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    else:
        base = os.path.join(os.path.expanduser("~"), ".config")
    path = os.path.join(base, APP)
    os.makedirs(path, exist_ok=True)
    return path


def human(size):
    value = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return "%d B" % value if unit == "B" else "%.1f %s" % (value, unit)
        value /= 1024


def bar(percent, width=20):
    return "█" * int(round(percent / 100.0 * width)) + " %4.1f%%" % percent


def scan(root, report=lambda text: None, cancel=None):
    """Walk root bottom-up. Returns (total_size, subdirs, largest) where total_size and subdirs are
    dicts keyed by directory path and largest is a list of (size, path), biggest first."""
    total, subdirs, heap, seen = {}, {}, [], 0
    for folder, dirnames, filenames in os.walk(root, topdown=False):
        if cancel is not None and cancel.is_set():
            return {}, {}, []
        direct = 0
        for name in filenames:
            path = os.path.join(folder, name)
            try:
                if os.path.islink(path):
                    continue
                size = os.path.getsize(path)
            except OSError:
                continue
            direct += size
            if len(heap) < KEEP_FILES:
                heapq.heappush(heap, (size, path))
            else:
                heapq.heappushpop(heap, (size, path))
        kids = [os.path.join(folder, d) for d in dirnames if os.path.join(folder, d) in total]
        subdirs[folder] = kids
        total[folder] = direct + sum(total[k] for k in kids)
        seen += 1
        if seen % 200 == 0:
            report("Scanned %d folders..." % seen)
    return total, subdirs, sorted(heap, reverse=True)


class Dusky(ttk.Frame):
    def __init__(self, root):
        super().__init__(root, padding=8)
        self.pack(fill="both", expand=True)
        self.root = root
        self.state_file = os.path.join(config_dir(), "state.json")
        self.inbox, self.cancel, self.worker = queue.Queue(), threading.Event(), None
        self.total, self.subdirs, self.largest, self.top = {}, {}, [], ""
        self.status = tk.StringVar(value="Choose a folder to measure.")
        self.build()
        self.start_dir = self.load_state().get("last_folder", "")
        root.bind("<Control-o>", lambda e: self.choose())
        root.bind("<BackSpace>", lambda e: self.up())
        root.bind("<F5>", lambda e: self.start(self.start_dir))
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.poll()

    def build(self):
        bar_ = ttk.Frame(self)
        bar_.pack(fill="x")
        ttk.Button(bar_, text="Choose folder...", command=self.choose).pack(side="left")
        ttk.Button(bar_, text="Up", command=self.up).pack(side="left", padx=4)
        ttk.Button(bar_, text="Rescan", command=lambda: self.start(self.start_dir)).pack(side="left")
        ttk.Label(bar_, textvariable=self.status).pack(side="left", padx=10)
        split = ttk.PanedWindow(self, orient="vertical")
        split.pack(fill="both", expand=True, pady=6)
        self.tree = ttk.Treeview(split, columns=("size", "share"), height=12)
        self.tree.heading("#0", text="Folder (double-click to drill down)")
        self.tree.heading("size", text="Size")
        self.tree.heading("share", text="Share of current view")
        self.tree.column("#0", width=380)
        self.tree.column("size", width=90, anchor="e")
        self.tree.column("share", width=200)
        self.tree.bind("<<TreeviewOpen>>", self.on_open)
        self.tree.bind("<Double-1>", self.on_double)
        self.files = ttk.Treeview(split, columns=("size",), show="headings", height=8)
        self.files.heading("size", text="Top 20 largest files in this view")
        self.files.column("size", width=600, anchor="w")
        split.add(self.tree, weight=3)
        split.add(self.files, weight=2)

    def choose(self):
        path = filedialog.askdirectory()
        if path:
            self.start(path)

    def start(self, path):
        if not path or (self.worker and self.worker.is_alive()):
            return
        self.cancel.clear()
        self.status.set("Scanning...")
        self.worker = threading.Thread(target=self.run, args=(path,), daemon=True)
        self.worker.start()

    def run(self, path):
        result = scan(path, lambda t: self.inbox.put(("status", t)), self.cancel)
        self.inbox.put(("done", (path, result)))

    def poll(self):
        try:
            while True:
                kind, payload = self.inbox.get_nowait()
                if kind == "status":
                    self.status.set(payload)
                else:
                    path, (self.total, self.subdirs, self.largest) = payload
                    self.start_dir = path
                    self.show(path)
        except queue.Empty:
            pass
        self.root.after(150, self.poll)

    def show(self, folder):
        self.top = folder
        self.tree.delete(*self.tree.get_children())
        size = self.total.get(folder, 0)
        self.status.set("%s: %s" % (folder, human(size)))
        self.add_children("", folder, size)
        prefix = folder.rstrip(os.sep) + os.sep
        self.files.delete(*self.files.get_children())
        for fsize, path in [f for f in self.largest if f[1].startswith(prefix)][:20]:
            self.files.insert("", "end", values=("%10s   %s" % (human(fsize), path),))

    def add_children(self, parent, folder, view_total):
        kids = sorted(self.subdirs.get(folder, []), key=lambda k: self.total[k], reverse=True)
        for kid in kids:
            percent = 100.0 * self.total[kid] / view_total if view_total else 0.0
            node = self.tree.insert(parent, "end", text=os.path.basename(kid), values=(human(self.total[kid]), bar(percent)),
                                    tags=(kid,))
            if self.subdirs.get(kid):
                self.tree.insert(node, "end", text="...")

    def path_of(self, node):
        tags = self.tree.item(node, "tags")
        return tags[0] if tags else ""

    def on_open(self, _event):
        node = self.tree.focus()
        kids = self.tree.get_children(node)
        if len(kids) == 1 and self.tree.item(kids[0], "text") == "...":
            self.tree.delete(kids[0])
            self.add_children(node, self.path_of(node), self.total.get(self.top, 0))

    def on_double(self, _event):
        path = self.path_of(self.tree.focus())
        if path:
            self.show(path)
            return "break"

    def up(self):
        parent = os.path.dirname(self.top)
        if self.top and self.total and self.top != self.start_dir and parent in self.total:
            self.show(parent)

    def load_state(self):
        try:
            with open(self.state_file, encoding="utf-8") as handle:
                return json.load(handle)
        except (OSError, ValueError):
            return {}

    def close(self):
        self.cancel.set()
        try:
            with open(self.state_file, "w", encoding="utf-8") as handle:
                json.dump({"last_folder": self.start_dir}, handle)
        except OSError:
            pass
        self.root.destroy()


def main():
    root = tk.Tk()
    root.title("dusky")
    root.minsize(640, 520)
    Dusky(root)
    root.mainloop()


if __name__ == "__main__":
    main()
