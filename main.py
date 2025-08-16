# Tkinter ToDo App - English version

import json
import os
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

DATA_FILE = "todos.json"

def load_todos():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_todos(todos):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(todos, f, ensure_ascii=False, indent=2)

class TodoApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("My To Do App")
        self.geometry("520x520")
        self.minsize(420, 420)

        self.todos = load_todos()  # [{id:int,text:str,done:bool}]
        self.filter_var = tk.StringVar(value="All")

        
        self._build_ui()
        self.bind_all("<Control-n>", lambda e: (self.entry.focus_set(), self.entry.select_range(0, 'end')))
        self.bind_all("<Control-s>", lambda e: self.save_all())
        self.bind_all("<Escape>",    lambda e: self.listbox.selection_clear(0, "end"))
        self.refresh_list()

    def _build_ui(self):
        # Top bar
        # Top bar (grid for better resizing and to show both managers)
        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")

        self.entry = ttk.Entry(top)
        add_btn = ttk.Button(top, text="Add", command=self.add_todo)

        top.columnconfigure(0, weight=1)   # entry grows
        top.columnconfigure(1, weight=0)

        self.entry.grid(row=0, column=0, sticky="ew", padx=(0,8))
        add_btn.grid(row=0, column=1)
        self.entry.bind("<Return>", lambda e: self.add_todo())

        # top = ttk.Frame(self, padding=8)
        # top.pack(fill="x")

        # self.entry = ttk.Entry(top)
        # self.entry.pack(side="left", fill="x", expand=True, padx=(0,8))
        # self.entry.bind("<Return>", lambda e: self.add_todo())

        # ttk.Button(top, text="Add", command=self.add_todo).pack(side="left")
        

        # Controls
        controls = ttk.Frame(self, padding=(8,0))
        controls.pack(fill="x", pady=(6,0))

        ttk.Label(controls, text="Filter:").pack(side="left")
        self.filter_box = ttk.Combobox(
            controls,
            textvariable=self.filter_var,
            values=["All","Active","Completed"],
            state="readonly",
            width=14,
        )
        self.filter_box.pack(side="left", padx=(4,12))
        self.filter_box.bind("<<ComboboxSelected>>", lambda e: self.refresh_list())

        self.counter_lbl = ttk.Label(controls, text="0 pending")
        self.counter_lbl.pack(side="right")

        # Listbox + scrollbar
        list_frame = ttk.Frame(self, padding=8)
        list_frame.pack(fill="both", expand=True)

        self.listbox = tk.Listbox(
            list_frame,
            selectmode="extended",
            activestyle="none",
        )
        self.listbox.pack(side="left", fill="both", expand=True)
        self.listbox.bind("<Delete>", lambda e: self.delete_selected())
        self.listbox.bind("<Double-1>", lambda e: self.toggle_selected())

        yscroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        yscroll.pack(side="right", fill="y")
        self.listbox.config(yscrollcommand=yscroll.set)

        # Actions
        actions = ttk.Frame(self, padding=8)
        actions.pack(fill="x")

        ttk.Button(actions, text="Toggle", command=self.toggle_selected).pack(side="left")
        ttk.Button(actions, text="Edit", command=self.edit_selected).pack(side="left", padx=(6,0))
        ttk.Button(actions, text="Delete", command=self.delete_selected).pack(side="left", padx=(6,0))
        ttk.Button(actions, text="Clear Completed", command=self.clear_completed).pack(side="left", padx=(6,0))
        ttk.Button(actions, text="Save", command=self.save_all).pack(side="right")

        # Status
        self.status = ttk.Label(self, anchor="w", padding=8)
        self.status.pack(fill="x")

    # Core logic
    def add_todo(self):
        text = self.entry.get().strip()
        if not text:
            return
        self.todos.append({"id": self._next_id(), "text": text, "done": False})
        self.entry.delete(0, tk.END)
        self.refresh_list()
        self._toast("Task added")

    def edit_selected(self):
        idxs = self._selected_real_indexes()
        if not idxs:
            return
        if len(idxs) > 1:
            messagebox.showinfo("Edit", "Select only one task")
            return
        i = idxs[0]
        current = self.todos[i]["text"]
        new_text = simpledialog.askstring("Edit task", "New text:", initialvalue=current, parent=self)
        if new_text is None:
            return
        self.todos[i]["text"] = new_text.strip() or current
        self.refresh_list()
        self._toast("Task updated")

    def delete_selected(self):
        idxs = sorted(self._selected_real_indexes(), reverse=True)
        if not idxs:
            return
        for i in idxs:
            del self.todos[i]
        self.refresh_list()
        self._toast("Tasks deleted")

    def toggle_selected(self):
        idxs = self._selected_real_indexes()
        if not idxs:
            return
        for i in idxs:
            self.todos[i]["done"] = not self.todos[i]["done"]
        self.refresh_list()

    def clear_completed(self):
        self.todos = [t for t in self.todos if not t["done"]]
        self.refresh_list()
        self._toast("Completed tasks cleared")

    def save_all(self):
        save_todos(self.todos)
        self._toast("Saved to todos.json")

    # Helpers
    def _next_id(self):
        return (max((t["id"] for t in self.todos), default=0) + 1) if self.todos else 1

    def _matches_filter(self, todo):
        f = self.filter_var.get()
        if f == "Active":
            return not todo["done"]
        if f == "Completed":
            return todo["done"]
        return True

    def _visible_todos(self):
        return [t for t in self.todos if self._matches_filter(t)]

    def _selected_real_indexes(self):
        # map selection in listbox (visible) to indexes in self.todos
        visible = self._visible_todos()
        sel = list(self.listbox.curselection())
        ids = [visible[i]["id"] for i in sel]
        real = []
        for i, t in enumerate(self.todos):
            if t["id"] in ids and self._matches_filter(t):
                real.append(i)
        return real

    def refresh_list(self):
        self.listbox.delete(0, tk.END)
        for t in self._visible_todos():
            prefix = "[x]" if t["done"] else "[ ]"
            self.listbox.insert(tk.END, f"{prefix} {t['text']}")
        remaining = len([t for t in self.todos if not t["done"]])
        self.counter_lbl.config(text=f"{remaining} pending out of {len(self.todos)}")
        # autosave on every change
        save_todos(self.todos)

    def _toast(self, msg):
        self.status.config(text=msg)
        self.after(1800, lambda: self.status.config(text=""))

if __name__ == "__main__":
    app = TodoApp()
    app.mainloop()
