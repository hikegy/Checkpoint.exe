import json
import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from datetime import datetime
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "checkpoint.db"
BG, PANEL, ALT = "#111018", "#1d1926", "#262131"
TEXT, MUTED, ACCENT, ACCENT_DARK = "#eeeaf5", "#a59caf", "#bd91ff", "#38264f"


def timestamp():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def foreground_title():
    try:
        import ctypes
        api = ctypes.windll.user32
        hwnd = api.GetForegroundWindow()
        length = api.GetWindowTextLengthW(hwnd)
        buffer = ctypes.create_unicode_buffer(length + 1)
        api.GetWindowTextW(hwnd, buffer, length + 1)
        return buffer.value.strip()
    except Exception:
        return ""


class Store:
    def __init__(self):
        self.db = sqlite3.connect(DB_PATH)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS checkpoints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL, project TEXT NOT NULL DEFAULT '',
            context TEXT NOT NULL DEFAULT '', next_step TEXT NOT NULL DEFAULT '',
            window_title TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL)""")
        self.db.commit()

    def create(self, title, project, context, next_step, window_title):
        self.db.execute("""INSERT INTO checkpoints
            (title, project, context, next_step, window_title, created_at)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (title, project, context, next_step, window_title, timestamp()))
        self.db.commit()

    def all(self, query=""):
        if query.strip():
            p = f"%{query.strip()}%"
            return self.db.execute("""SELECT * FROM checkpoints
                WHERE title LIKE ? OR project LIKE ? OR context LIKE ? OR next_step LIKE ?
                ORDER BY created_at DESC""", (p, p, p, p)).fetchall()
        return self.db.execute("SELECT * FROM checkpoints ORDER BY created_at DESC").fetchall()

    def get(self, ident):
        return self.db.execute("SELECT * FROM checkpoints WHERE id=?", (ident,)).fetchone()

    def delete(self, ident):
        self.db.execute("DELETE FROM checkpoints WHERE id=?", (ident,))
        self.db.commit()

    def close(self):
        self.db.close()


class App:
    def __init__(self, root):
        self.root, self.store, self.selected = root, Store(), None
        root.title("Checkpoint.exe")
        root.geometry("1040x700")
        root.minsize(820, 560)
        root.configure(bg=BG)
        self.build()
        self.refresh()
        root.protocol("WM_DELETE_WINDOW", self.close)

    def label(self, parent, text, color=TEXT, size=9, bold=False):
        return tk.Label(parent, text=text, bg=parent.cget("bg"), fg=color,
                        font=("Segoe UI", size, "bold" if bold else "normal"))

    def button(self, parent, text, command, primary=False):
        return tk.Button(parent, text=text, command=command, relief="flat", cursor="hand2",
            bg=ACCENT_DARK if primary else ALT, fg=TEXT, activebackground="#4b3567",
            activeforeground="white", font=("Segoe UI", 9, "bold" if primary else "normal"),
            padx=13, pady=8, bd=0)

    def build(self):
        shell = tk.Frame(self.root, bg=BG, padx=24, pady=20)
        shell.pack(fill="both", expand=True)
        head = tk.Frame(shell, bg=BG); head.pack(fill="x", pady=(0, 18))
        titlebox = tk.Frame(head, bg=BG); titlebox.pack(side="left")
        self.label(titlebox, "CHECKPOINT.EXE", ACCENT, 22, True).pack(anchor="w")
        self.label(titlebox, "Keep your place. Pick up where you left off.", MUTED).pack(anchor="w")
        self.button(head, "+ New checkpoint", self.new_checkpoint, True).pack(side="right", padx=(8, 0))
        self.button(head, "Export", self.export_data).pack(side="right", padx=(8, 0))
        self.button(head, "Import", self.import_data).pack(side="right")

        body = tk.Frame(shell, bg=BG); body.pack(fill="both", expand=True)
        left = tk.Frame(body, bg=BG, width=440); left.pack(side="left", fill="both", expand=True, padx=(0, 14))
        left.pack_propagate(False)
        self.search_var = tk.StringVar()
        search = tk.Entry(left, textvariable=self.search_var, bg=ALT, fg=TEXT,
                          insertbackground=TEXT, relief="flat", font=("Segoe UI", 10))
        search.pack(fill="x", ipady=9, pady=(0, 10))
        self.search_var.trace_add("write", lambda *_: self.refresh())
        self.label(left, "RECENT CHECKPOINTS", MUTED, 8, True).pack(anchor="w", pady=(4, 8))
        style = ttk.Style(); style.theme_use("clam")
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT,
                        rowheight=34, borderwidth=0, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background=ALT, foreground=MUTED, relief="flat")
        style.map("Treeview", background=[("selected", ACCENT_DARK)], foreground=[("selected", TEXT)])
        self.tree = ttk.Treeview(left, columns=("project", "date"), show="tree headings", selectmode="browse")
        self.tree.heading("#0", text="Checkpoint"); self.tree.heading("project", text="Project")
        self.tree.heading("date", text="Saved")
        self.tree.column("#0", width=210); self.tree.column("project", width=100); self.tree.column("date", width=105)
        self.tree.pack(fill="both", expand=True); self.tree.bind("<<TreeviewSelect>>", self.select_item)

        right = tk.Frame(body, bg=PANEL, padx=20, pady=18, width=430)
        right.pack(side="right", fill="both"); right.pack_propagate(False)
        self.detail_title = tk.Label(right, text="Select a checkpoint", bg=PANEL, fg=TEXT,
            font=("Segoe UI", 16, "bold"), anchor="w", justify="left", wraplength=380)
        self.detail_title.pack(fill="x")
        self.meta = tk.Label(right, text="Your saved context will appear here.", bg=PANEL, fg=MUTED,
                             font=("Segoe UI", 9), anchor="w")
        self.meta.pack(fill="x", pady=(6, 18))
        self.label(right, "WHAT I WAS WORKING ON", ACCENT, 8, True).pack(anchor="w")
        self.context = self.readonly_text(right, 7); self.context.pack(fill="x", pady=(6, 16))
        self.label(right, "NEXT STEP", ACCENT, 8, True).pack(anchor="w")
        self.next_step = self.readonly_text(right, 4); self.next_step.pack(fill="x", pady=(6, 14))
        self.window = tk.Label(right, text="", bg=PANEL, fg=MUTED, font=("Segoe UI", 8),
                               anchor="w", justify="left", wraplength=380)
        self.window.pack(fill="x", pady=(0, 12))
        actions = tk.Frame(right, bg=PANEL); actions.pack(fill="x", side="bottom")
        self.button(actions, "Copy next step", self.copy_next).pack(side="left")
        self.button(actions, "Delete", self.delete_selected).pack(side="right")
        self.status = tk.StringVar(value="Local database · Nothing leaves this device")
        tk.Label(shell, textvariable=self.status, bg=BG, fg="#766e82",
                 font=("Segoe UI", 8), anchor="w").pack(fill="x", pady=(12, 0))

    def readonly_text(self, parent, height):
        w = tk.Text(parent, height=height, wrap="word", bg=ALT, fg=TEXT, relief="flat",
                    font=("Segoe UI", 9), padx=10, pady=9)
        w.configure(state="disabled"); return w

    def set_text(self, widget, value):
        widget.configure(state="normal"); widget.delete("1.0", "end")
        widget.insert("1.0", value or "—"); widget.configure(state="disabled")

    def refresh(self):
        for item in self.tree.get_children(): self.tree.delete(item)
        for row in self.store.all(self.search_var.get()):
            try: saved = datetime.fromisoformat(row["created_at"]).astimezone().strftime("%b %d, %H:%M")
            except Exception: saved = row["created_at"][:16]
            self.tree.insert("", "end", iid=str(row["id"]), text=row["title"],
                             values=(row["project"] or "—", saved))
        if self.selected and self.tree.exists(str(self.selected)):
            self.tree.selection_set(str(self.selected))
        elif not self.tree.get_children(): self.clear_detail()

    def clear_detail(self):
        self.selected = None; self.detail_title.config(text="No checkpoint selected")
        self.meta.config(text="Create a checkpoint when you need to pause a task.")
        self.set_text(self.context, ""); self.set_text(self.next_step, "")
        self.window.config(text="")

    def select_item(self, _event=None):
        chosen = self.tree.selection()
        if not chosen: return
        self.selected = int(chosen[0]); row = self.store.get(self.selected)
        if not row: return
        self.detail_title.config(text=row["title"])
        try: saved = datetime.fromisoformat(row["created_at"]).astimezone().strftime("%A, %B %d, %Y · %H:%M")
        except Exception: saved = row["created_at"]
        self.meta.config(text=f'{row["project"] or "Unassigned project"}  ·  {saved}')
        self.set_text(self.context, row["context"]); self.set_text(self.next_step, row["next_step"])
        self.window.config(text=f'Captured window: {row["window_title"]}' if row["window_title"] else "Captured window: Not available")

    def new_checkpoint(self):
        dialog = tk.Toplevel(self.root); dialog.title("New checkpoint")
        dialog.geometry("540x570"); dialog.resizable(False, False); dialog.configure(bg=BG)
        dialog.transient(self.root); dialog.grab_set()
        pad = tk.Frame(dialog, bg=BG, padx=22, pady=20); pad.pack(fill="both", expand=True)
        self.label(pad, "SAVE A CHECKPOINT", ACCENT, 16, True).pack(anchor="w")
        self.label(pad, "Capture enough context to make restarting easy.", MUTED).pack(anchor="w", pady=(4, 16))
        def field(caption):
            self.label(pad, caption, TEXT, 8, True).pack(anchor="w", pady=(8, 5))
            entry = tk.Entry(pad, bg=ALT, fg=TEXT, insertbackground=TEXT, relief="flat", font=("Segoe UI", 10))
            entry.pack(fill="x", ipady=8); return entry
        title = field("CHECKPOINT TITLE"); project = field("PROJECT (OPTIONAL)")
        self.label(pad, "WHAT WERE YOU WORKING ON?", TEXT, 8, True).pack(anchor="w", pady=(12, 5))
        context = tk.Text(pad, height=5, bg=ALT, fg=TEXT, insertbackground=TEXT, relief="flat",
                          font=("Segoe UI", 9), padx=9, pady=8, wrap="word"); context.pack(fill="x")
        self.label(pad, "WHAT SHOULD HAPPEN NEXT?", TEXT, 8, True).pack(anchor="w", pady=(12, 5))
        next_step = tk.Text(pad, height=4, bg=ALT, fg=TEXT, insertbackground=TEXT, relief="flat",
                            font=("Segoe UI", 9), padx=9, pady=8, wrap="word"); next_step.pack(fill="x")
        captured = foreground_title()
        if captured: self.label(pad, f"Active window detected: {captured[:75]}", MUTED, 8).pack(anchor="w", pady=(9, 0))
        def save():
            if not title.get().strip():
                messagebox.showwarning("Title required", "Give this checkpoint a short title.", parent=dialog); return
            self.store.create(title.get().strip(), project.get().strip(),
                context.get("1.0", "end").strip(), next_step.get("1.0", "end").strip(), captured)
            dialog.destroy(); self.status.set("Checkpoint saved locally"); self.refresh()
            items = self.tree.get_children()
            if items: self.tree.selection_set(items[0]); self.select_item()
        buttons = tk.Frame(pad, bg=BG); buttons.pack(fill="x", pady=(16, 0))
        self.button(buttons, "Cancel", dialog.destroy).pack(side="right", padx=(8, 0))
        self.button(buttons, "Save checkpoint", save, True).pack(side="right")
        title.focus_set()

    def copy_next(self):
        if not self.selected: return
        row = self.store.get(self.selected)
        if row and row["next_step"]:
            self.root.clipboard_clear(); self.root.clipboard_append(row["next_step"])
            self.status.set("Next step copied to clipboard")
        else: self.status.set("This checkpoint has no next step")

    def delete_selected(self):
        if not self.selected: return
        row = self.store.get(self.selected)
        if row and messagebox.askyesno("Delete checkpoint", f'Delete "{row["title"]}"? This cannot be undone.'):
            self.store.delete(self.selected); self.selected = None; self.refresh(); self.clear_detail()
            self.status.set("Checkpoint deleted")

    def export_data(self):
        path = filedialog.asksaveasfilename(title="Export checkpoints", defaultextension=".json",
            filetypes=[("JSON backup", "*.json")], initialfile="checkpoint-backup.json")
        if not path: return
        try:
            data = {"app": "Checkpoint.exe", "version": "1.0.0", "exported_at": timestamp(),
                    "checkpoints": [dict(row) for row in self.store.all()]}
            Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            self.status.set("Backup exported"); messagebox.showinfo("Export complete", "Your checkpoint backup has been exported.")
        except Exception as exc: messagebox.showerror("Export failed", str(exc))

    def import_data(self):
        path = filedialog.askopenfilename(title="Import checkpoint backup",
            filetypes=[("JSON backup", "*.json"), ("All files", "*.*")])
        if not path: return
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            records = data.get("checkpoints", data) if isinstance(data, dict) else data
            if not isinstance(records, list): raise ValueError("The selected file does not contain a checkpoint list.")
            count = 0
            for item in records:
                if isinstance(item, dict) and str(item.get("title", "")).strip():
                    self.store.create(str(item["title"])[:200], str(item.get("project", ""))[:120],
                        str(item.get("context", "")), str(item.get("next_step", "")),
                        str(item.get("window_title", ""))[:500]); count += 1
            self.refresh(); self.status.set(f"Imported {count} checkpoint(s)")
            messagebox.showinfo("Import complete", f"Imported {count} checkpoint(s).")
        except Exception as exc: messagebox.showerror("Import failed", str(exc))

    def close(self):
        self.store.close(); self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
