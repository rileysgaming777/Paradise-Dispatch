import datetime
import tkinter as tk
from tkinter import ttk


class DualSortedCAD:
    def __init__(self, root):
        self.root = root
        self.root.title("Paradise Dispatch")
        self.root.geometry("1600x950")
        self.root.configure(bg="#0a0a0a")

        self.timers = {}
        self.cmd_history = []
        self.history_idx = -1

        self.setup_data()
        self.setup_styles()
        self.build_ui()
        self.bind_events()
        self.tick()

    def setup_data(self):
        self.colors = {
            "10-8": "#143d14", "10-97": "#002b80", "10-23": "#b38600",
            "10-6": "#804000", "10-5": "#4b0082", "10-7": "#212121"
        }

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background="#050505", foreground="#e0e0e0", fieldbackground="#050505", rowheight=30,
                        font=('Consolas', 10))
        style.configure("Treeview.Heading", background="#1a1a1a", foreground="#00d4ff", font=('Impact', 11))
        style.map("Treeview", background=[('selected', '#004d99')])

    def build_ui(self):
        # TOP TOOLBAR
        toolbar = tk.Frame(self.root, bg="#1a1a1a", pady=5)
        toolbar.pack(fill="x")
        tk.Button(toolbar, text="+ UNIT", bg="#006400", fg="white", font=('Arial', 8, 'bold'), width=10,
                  command=self.add_unit_popup).pack(side="left", padx=5)
        tk.Button(toolbar, text="- UNIT", bg="#8B0000", fg="white", font=('Arial', 8, 'bold'), width=10,
                  command=self.remove_unit).pack(side="left", padx=2)
        tk.Label(toolbar, text=" | ", bg="#1a1a1a", fg="#555").pack(side="left", padx=5)
        for code in ["10-8", "10-97", "10-23", "10-6", "10-5", "10-7"]:
            tk.Button(toolbar, text=code, bg=self.colors.get(code, "#333"), fg="white", width=8,
                      font=('Arial', 9, 'bold'),
                      command=lambda c=code: self.set_status_direct(None, c)).pack(side="left", padx=2)

        main_panes = tk.PanedWindow(self.root, orient="vertical", bg="#0a0a0a", sashwidth=4)
        main_panes.pack(fill="both", expand=True, padx=5, pady=5)

        # UNITS TABLE (Sorted by ID)
        u_frame = tk.LabelFrame(main_panes, text=" FIELD UNITS (Sorted by Callsign) ", bg="#0a0a0a", fg="#00d4ff",
                                font=('Arial', 10, 'bold'))
        self.u_tree = ttk.Treeview(u_frame, columns=("Callsign", "Name", "Last Postal", "Status", "Time on Task"), show="headings")
        for c, w in [("Callsign", 100), ("Name", 150), ("Last Postal", 200), ("Status", 100), ("Time on Task", 80)]:
            self.u_tree.heading(c, text=c.upper())
            self.u_tree.column(c, width=w, anchor="center")
        for code, color in self.colors.items(): self.u_tree.tag_configure(code, background=color)
        self.u_tree.pack(fill="both", expand=True)
        main_panes.add(u_frame, height=350)

        # INCIDENTS TABLE (Sorted by Postal)
        c_frame = tk.LabelFrame(main_panes, text=" ACTIVE INCIDENTS (Sorted by Postal) ", bg="#0a0a0a", fg="#fab1a0",
                                font=('Arial', 10, 'bold'))
        qc_frm = tk.Frame(c_frame, bg="#0a0a0a")
        qc_frm.pack(fill="x")
        tk.Button(qc_frm, text="+ CREATE CALL", bg="#004d99", fg="white", font=('Arial', 8, 'bold'),
                  command=self.add_call_popup).pack(side="left", padx=5)
        for c in ["10-11", "10-80", "10-50", "10-13", "10-70", "10-68"]:
            tk.Button(qc_frm, text=c, bg="#222", fg="#bbb", bd=0, width=6,
                      command=lambda x=c: self.quick_call_popup(x)).pack(side="left", padx=1)
        self.c_tree = ttk.Treeview(c_frame, columns=("Postal", "Incident", "Units"), show="headings")
        for c, w in [("Postal", 80), ("Incident", 120), ("Units", 500)]:
            self.c_tree.heading(c, text=c.upper())
            self.c_tree.column(c, width=w, anchor="center")
        self.c_tree.pack(fill="both", expand=True)
        main_panes.add(c_frame, height=200)

        # ACTION BAR
        action_bar = tk.Frame(self.root, bg="#1a1a1a", pady=8)
        action_bar.pack(fill="x", padx=5)
        tk.Button(action_bar, text="ATTACH UNIT", bg="#003366", fg="white", font=('Impact', 11), width=20,
                  command=self.attach_ui).pack(side="left", padx=5)
        tk.Button(action_bar, text="CLEAR INCIDENT", bg="#660000", fg="white", font=('Impact', 11), width=20,
                  command=self.clear_ui).pack(side="left", padx=5)
        tk.Button(action_bar, text="FORM UNION", bg="#d35400", fg="white", font=('Arial', 9, 'bold'),
                  command=self.form_union_ui).pack(side="left", padx=20)
        tk.Button(action_bar, text="SPLIT UNION", bg="#444", fg="white", font=('Arial', 9, 'bold'),
                  command=self.split_union_ui).pack(side="left", padx=5)

        # LOG & CONSOLE
        l_frame = tk.LabelFrame(self.root, text=" RADIO LOG ", bg="#0a0a0a", fg="#00ff00", font=('Arial', 10, 'bold'))
        l_frame.pack(fill="x", padx=5, pady=5)
        self.log_widget = tk.Text(l_frame, bg="#050505", fg="#00ff00", font=('Consolas', 9), height=6, state="disabled")
        self.log_widget.pack(fill="x")

        cmd_frame = tk.Frame(self.root, bg="#00d4ff", pady=2)
        cmd_frame.pack(fill="x", side="bottom")
        tk.Label(cmd_frame, text=" CMD> ", bg="#00d4ff", fg="black", font=('Consolas', 10, 'bold')).pack(side="left")
        self.cmd_entry = tk.Entry(cmd_frame, bg="black", fg="white", insertbackground="white", font=('Consolas', 12),
                                  bd=0)
        self.cmd_entry.pack(fill="x", side="left", expand=True, padx=5)

    # --- SORTING LOGIC ---
    def sort_all(self):
        # Sort Units Alphanumerically by ID
        u_items = [(self.u_tree.set(k, "Callsign"), k) for k in self.u_tree.get_children('')]
        u_items.sort()
        for index, (val, k) in enumerate(u_items):
            self.u_tree.move(k, '', index)

        # Sort Calls Alphanumerically by Postal
        c_items = [(self.c_tree.set(k, "Postal"), k) for k in self.c_tree.get_children('')]
        c_items.sort()
        for index, (val, k) in enumerate(c_items):
            self.c_tree.move(k, '', index)

    def bind_events(self):
        self.u_tree.bind("<Double-1>", self.on_double_click_unit)
        self.c_tree.bind("<Double-1>", self.on_double_click_call)
        self.cmd_entry.bind("<Return>", self.process_command)
        self.cmd_entry.bind("<Up>", self.navigate_history)
        self.cmd_entry.bind("<Down>", self.navigate_history)
        self.cmd_entry.focus_set()

    def on_double_click_unit(self, event):
        item = self.u_tree.identify_row(event.y)
        col = self.u_tree.identify_column(event.x)
        if not item: return
        vals = list(self.u_tree.item(item, 'values'))
        if col == "#1":
            new = self.get_input("Edit Unit", "Enter New Callsign:", vals[0])
            if new: vals[0] = new.upper()
        elif col == "#2":
            new = self.get_input("Edit Unit", "Enter New Name:", vals[1])
            if new: vals[1] = new.upper()
        elif col == "#3":
            new = self.get_input("Edit Unit", "Enter New Postal:", vals[2])
            if new: vals[2] = new.upper()
        elif col == "#4":
            new = self.get_input("Edit Unit", "Enter New Status:", vals[3])
            if new: vals[3] = new.upper()
        self.u_tree.item(item, values=vals)
        self.sort_all()

    def on_double_click_call(self, event):
        item = self.c_tree.identify_row(event.y)
        col = self.c_tree.identify_column(event.x)
        if not item: return
        vals = list(self.c_tree.item(item, 'values'))
        if col == "#1":
            new = self.get_input("Edit Call", "New Postal:", vals[0])
            if new: vals[0] = new
        elif col == "#2":
            new = self.get_input("Edit Call", "New Code:", vals[1])
            if new: vals[1] = new.upper()
        self.c_tree.item(item, values=vals)
        self.sort_all()

    def navigate_history(self, event):
        if not self.cmd_history: return
        if event.keysym == "Up":
            self.history_idx = max(0, self.history_idx - 1) if self.history_idx != -1 else len(self.cmd_history) - 1
        else:
            self.history_idx = min(len(self.cmd_history) - 1, self.history_idx + 1)
        self.cmd_entry.delete(0, tk.END);
        self.cmd_entry.insert(0, self.cmd_history[self.history_idx])

    def process_command(self, event):
        raw = self.cmd_entry.get().strip().upper()
        if not raw: return
        self.cmd_history.append(raw);
        self.history_idx = -1;
        self.cmd_entry.delete(0, tk.END)
        parts = raw.split(" ")
        cmd = parts[0]
        try:
            if cmd == "L" and len(parts) >= 3:
                self.add_unit_direct_cmd(parts[1], " ".join(parts[2:]))
            elif cmd == "C" and len(parts) >= 3:
                self.add_call_direct_cmd(parts[1], " ".join(parts[2:]))
            elif cmd == "A" and len(parts) == 3:
                self.attach_direct(parts[1], parts[2])
            elif cmd == "S" and len(parts) == 3:
                self.set_status_direct(parts[1], parts[2])
            elif cmd == "X" and len(parts) == 2:
                self.clear_call_direct(parts[1])
            elif cmd == "U" and len(parts) >= 4:
                self.form_union_direct(parts[1:-1], parts[-1])
            else:
                self.log(f"INVALID CMD: {raw}")
        except Exception as e:
            self.log(f"CMD ERR: {str(e)}")
        self.sort_all()

    def log(self, msg):
        self.log_widget.config(state="normal")
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        self.log_widget.insert("end", f"[{ts}] {msg}\n")
        self.log_widget.see("end");
        self.log_widget.config(state="disabled")

    def get_input(self, title, prompt, default=""):
        dialog = tk.Toplevel(self.root)
        dialog.title(title);
        dialog.geometry("350x150");
        dialog.configure(bg="#222")
        dialog.attributes("-topmost", True);
        dialog.transient(self.root);
        dialog.grab_set()
        tk.Label(dialog, text=prompt, bg="#222", fg="white").pack(pady=10)
        entry = tk.Entry(dialog, bg="black", fg="white", insertbackground="white")
        entry.insert(0, default);
        entry.pack(pady=5, padx=20, fill="x");
        entry.focus_set()
        res = {"v": None}

        def ok(e=None): res["v"] = entry.get().strip(); dialog.destroy()

        entry.bind("<Return>", ok)
        tk.Button(dialog, text="CONFIRM", command=ok, width=15).pack(pady=10)
        self.root.wait_window(dialog)
        return res["v"]

    def set_status_direct(self, uid, code):
        code = code if "10-" in code else f"10-{code}"
        items = self.get_union_items(uid) if uid else [s for s in self.u_tree.selection()]
        for i in items:
            v = list(self.u_tree.item(i, 'values'))
            if code in ["10-8", "10-7"]: self.scrub_from_calls(v[0])
            if code == "10-23":
                for c in self.c_tree.get_children():
                    cv = self.c_tree.item(c, 'values')
                    if v[0] in cv[2]: v[2] = cv[0]
            v[3] = code;
            self.timers[v[0]] = datetime.datetime.now()
            self.u_tree.item(i, values=v, tags=(code,))
            self.log(f"{v[0]} STATUS {code}")

    def get_union_items(self, uid):
        prefix = uid.split(" | ")[0] if " | " in uid else None
        return [i for i in self.u_tree.get_children() if self.u_tree.item(i, 'values')[0] == uid or (
                    prefix and self.u_tree.item(i, 'values')[0].startswith(prefix + " | "))]

    def attach_direct(self, uid, pos):
        call_item = next((c for c in self.c_tree.get_children() if self.c_tree.item(c, 'values')[0] == pos), None)
        if not call_item: return
        cv = list(self.c_tree.item(call_item, 'values'))
        for i in self.get_union_items(uid):
            uv = list(self.u_tree.item(i, 'values'))
            self.scrub_from_calls(uv[0])
            curr = [u.strip() for u in cv[2].split(",")]
            if uv[0] not in curr: cv[2] = uv[0] if cv[2] == "---" else f"{cv[2]}, {uv[0]}"
            uv[3] = "10-97";
            self.timers[uv[0]] = datetime.datetime.now()
            self.u_tree.item(i, values=uv, tags=("10-97",))
            self.log(f"{uv[0]} ATTACHED @ {pos}")
        self.c_tree.item(call_item, values=cv)

    def clear_call_direct(self, pos):
        for c in self.c_tree.get_children():
            cv = self.c_tree.item(c, 'values')
            if cv[0] == pos:
                units = [u.strip() for u in cv[2].split(",") if u.strip() != "---"]
                for u in units: self.set_status_direct(u, "10-6")
                self.c_tree.delete(c);
                self.log(f"CALL @ {pos} CLEARED.")

    def scrub_from_calls(self, uid):
        for i in self.c_tree.get_children():
            v = list(self.c_tree.item(i, 'values'))
            u_list = [u.strip() for u in v[2].split(",")]
            if uid in u_list:
                u_list.remove(uid);
                v[2] = ", ".join(u_list) if u_list else "---"
                self.c_tree.item(i, values=v)

    def form_union_direct(self, uids, num):
        for i in self.u_tree.get_children():
            v = list(self.u_tree.item(i, 'values'))
            if any(u in v[0] for u in uids):
                if " | " not in v[0]: v[0] = f"U{num} | {v[0]}"
                self.u_tree.item(i, values=v)
        self.log(f"UNION U{num} FORMED.")

    def attach_ui(self):
        u_sel, c_sel = self.u_tree.selection(), self.c_tree.selection()
        if u_sel and c_sel:
            pos = self.c_tree.item(c_sel[0], 'values')[0]
            for s in u_sel: self.attach_direct(self.u_tree.item(s, 'values')[0], pos)

    def clear_ui(self):
        for s in self.c_tree.selection(): self.clear_call_direct(self.c_tree.item(s, 'values')[0])

    def form_union_ui(self):
        sel = self.u_tree.selection()
        if len(sel) < 2: return
        num = self.get_input("Union", "Union ID:")
        if num: self.form_union_direct([self.u_tree.item(i, 'values')[0] for i in sel], num)
        self.sort_all()

    def split_union_ui(self):
        for i in self.u_tree.selection():
            v = list(self.u_tree.item(i, 'values'))
            if " | " in v[0]: v[0] = v[0].split(" | ")[1]; self.u_tree.item(i, values=v)
        self.log("UNION SPLIT.");
        self.sort_all()

    def add_unit_popup(self):
        uid = self.get_input("New Unit", "Callsign:")
        if uid: self.add_unit_direct_cmd(uid.upper(), (self.get_input("New Unit", "Name:") or "UNK").upper())
        self.sort_all()

    def add_call_popup(self):
        pos = self.get_input("New Call", "Postal:")
        if pos: self.add_call_direct_cmd(pos, (self.get_input("New Call", "Type:") or "10-10").upper())
        self.sort_all()

    def quick_call_popup(self, code):
        pos = self.get_input("Quick Call", f"Postal for {code}:")
        if pos: self.add_call_direct_cmd(pos, code)
        self.sort_all()

    def add_unit_direct_cmd(self, uid, name):
        self.u_tree.insert("", "end", values=(uid, name, "---", "10-8", "00:00"), tags=("10-8",))
        self.timers[uid] = datetime.datetime.now();
        self.log(f"UNIT {uid} ON DUTY.")

    def add_call_direct_cmd(self, pos, ctype):
        self.c_tree.insert("", "end", values=(pos, ctype, "---"));
        self.log(f"CALL OPENED: {ctype} @ {pos}")

    def remove_unit(self):
        for s in self.u_tree.selection():
            uid = self.u_tree.item(s, 'values')[0]
            if uid in self.timers: del self.timers[uid]
            self.u_tree.delete(s)

    def tick(self):
        now = datetime.datetime.now()
        for i in self.u_tree.get_children():
            v = list(self.u_tree.item(i, 'values'))
            if v[0] in self.timers:
                delta = int((now - self.timers[v[0]]).total_seconds())
                v[4] = f"{delta // 60:02}:{delta % 60:02}";
                self.u_tree.item(i, values=v)
        self.root.after(1000, self.tick)


if __name__ == "__main__":
    root = tk.Tk();
    app = DualSortedCAD(root);
    root.mainloop()