import tkinter as tk
from tkinter import ttk, messagebox
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import sqlite3, os
from datetime import datetime

db_path = os.path.join(os.path.dirname(__file__), "grindmap.db")

def connect():
    con = sqlite3.connect(db_path)
    con.execute("""CREATE TABLE IF NOT EXISTS problems (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        problem TEXT UNIQUE, topic TEXT, diff TEXT,
        company TEXT, platform TEXT, date TEXT)""")
    con.commit()
    return con

topics   = ["Arrays","Strings","Linked List","Trees","Graphs","DP","Sorting","Hashing","Stack/Queue","Recursion"]
diffs    = ["Easy","Medium","Hard"]
companies= ["Google","Amazon","Microsoft","Meta","Flipkart","Infosys","TCS","Other"]
platforms= ["LeetCode","GeeksforGeeks","HackerRank","Codeforces","Other"]

BG,PANEL,RED,GREEN,ORANGE,PURPLE,GREY,WHITE = "#0d0d0d","#1c1c2e","#e63946","#4caf50","#ff9800","#9c27b0","#888","#f0f0f0"

def btn(parent, text, cmd, color=RED, px=12):
    return tk.Button(parent, text=text, command=cmd, bg=color, fg=WHITE,
                     font=("Segoe UI",9,"bold"), relief="flat", padx=px, pady=4, cursor="hand2")

def lbl(parent, text, size=10, fg=WHITE, bold=False):
    return tk.Label(parent, text=text, bg=parent["bg"], fg=fg,
                    font=("Segoe UI", size, "bold" if bold else "normal"))

def combo(parent, values, width=16):
    c = ttk.Combobox(parent, values=values, width=width, state="readonly")
    c.current(0)
    return c


class GrindMap(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("GrindMap - DSA Tracker")
        self.geometry("960x620")
        self.configure(bg=BG)
        self._style()

        # header
        bar = tk.Frame(self, bg=PANEL, pady=10)
        bar.pack(fill="x")
        lbl(bar, "GrindMap", size=20, fg=RED, bold=True).pack(side="left", padx=20)
        lbl(bar, "DSA & Placement Readiness Tracker", fg=GREY).pack(side="left")

        # tabs
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=10, pady=10)
        t1, t2, t3 = [tk.Frame(self.nb, bg=BG) for _ in range(3)]
        for tab, name in zip([t1,t2,t3], ["   Add Problem   ","   View Problems   ","   Analytics   "]):
            self.nb.add(tab, text=name)
        self._add_tab(t1)
        self._view_tab(t2)
        self._chart_tab(t3)
        self.nb.bind("<<NotebookTabChanged>>", lambda e: [
            self.load_table()  if self.nb.index(self.nb.select())==1 else None,
            self.load_charts() if self.nb.index(self.nb.select())==2 else None])

    def _style(self):
        s = ttk.Style(); s.theme_use("clam")
        s.configure("TNotebook", background=BG, borderwidth=0)
        s.configure("TNotebook.Tab", background=PANEL, foreground=GREY, padding=[16,8], font=("Segoe UI",10))
        s.map("TNotebook.Tab", background=[("selected",RED)], foreground=[("selected",WHITE)])
        s.configure("Treeview", background=PANEL, foreground=WHITE, rowheight=28, fieldbackground=PANEL, font=("Segoe UI",9))
        s.configure("Treeview.Heading", background=RED, foreground=WHITE, font=("Segoe UI",9,"bold"))
        s.map("Treeview", background=[("selected",RED)])

    #  ADD 
    def _add_tab(self, parent):
        box = tk.Frame(parent, bg=PANEL, padx=40, pady=30)
        box.place(relx=.5, rely=.5, anchor="center")
        lbl(box, "Log a New Problem", size=14, fg=RED, bold=True).grid(row=0, column=0, columnspan=2, pady=(0,20))

        self.inputs = {}
        for i, (text, opts) in enumerate([("Problem Name",None),("Topic",topics),
                                           ("Difficulty",diffs),("Company",companies),("Platform",platforms)], 1):
            lbl(box, text).grid(row=i, column=0, sticky="w", pady=7, padx=(0,20))
            w = combo(box, opts, 25) if opts else tk.Entry(box, width=28, bg="#111", fg=WHITE,
                      insertbackground=WHITE, font=("Segoe UI",10), relief="flat", bd=5)
            w.grid(row=i, column=1, pady=7)
            self.inputs[text] = w

        bf = tk.Frame(box, bg=PANEL); bf.grid(row=6, column=0, columnspan=2, pady=20)
        btn(bf, "Save",  self.save_problem).pack(side="left", padx=6)
        btn(bf, "Clear", self.clear_form, "#333").pack(side="left", padx=6)
        self.msg = lbl(parent, "", fg=GREEN); self.msg.pack()

    def save_problem(self):
        name = self.inputs["Problem Name"].get().strip()
        if not name:
            messagebox.showerror("Missing", "Please enter the problem name."); return
        try:
            con = connect()
            con.execute("INSERT INTO problems(problem,topic,diff,company,platform,date) VALUES(?,?,?,?,?,?)",
                (name, self.inputs["Topic"].get(), self.inputs["Difficulty"].get(),
                 self.inputs["Company"].get(), self.inputs["Platform"].get(),
                 datetime.now().strftime("%Y-%m-%d")))
            con.commit(); con.close()
            self.msg.config(text=f'Saved: "{name}"')
            self.after(3000, lambda: self.msg.config(text=""))
            self.clear_form()
        except sqlite3.IntegrityError:
            messagebox.showwarning("Duplicate", f'"{name}" is already logged!')

    def clear_form(self):
        self.inputs["Problem Name"].delete(0, "end")
        for k in ["Topic","Difficulty","Company","Platform"]: self.inputs[k].current(0)

    #  VIEW
    def _view_tab(self, parent):
        top = tk.Frame(parent, bg=BG); top.pack(fill="x", padx=14, pady=8)
        lbl(top, "Topic:").pack(side="left")
        self.ft = combo(top, ["All"]+topics); self.ft.pack(side="left", padx=6)
        lbl(top, "Difficulty:").pack(side="left")
        self.fd = combo(top, ["All"]+diffs, 10); self.fd.pack(side="left", padx=6)
        btn(top, "Apply Filter",   self.load_table).pack(side="left", padx=8)
        btn(top, "Delete Selected", self.delete_row, "#333").pack(side="right", padx=6)

        cols = ("Problem","Topic","Difficulty","Company","Platform","Date")
        self.table = ttk.Treeview(parent, columns=cols, show="headings", height=18)
        for col, w in zip(cols, [210,120,90,110,120,100]):
            self.table.heading(col, text=col); self.table.column(col, width=w, anchor="center")
        sb = ttk.Scrollbar(parent, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=sb.set)
        self.table.pack(side="left", fill="both", expand=True, padx=(14,0), pady=4)
        sb.pack(side="right", fill="y", pady=4, padx=(0,4))

    def load_table(self):
        for r in self.table.get_children(): self.table.delete(r)
        q = "SELECT problem,topic,diff,company,platform,date FROM problems WHERE 1=1"
        p = []
        if self.ft.get() != "All": q += " AND topic=?"; p.append(self.ft.get())
        if self.fd.get() != "All": q += " AND diff=?";  p.append(self.fd.get())
        con = connect(); rows = con.execute(q, p).fetchall(); con.close()
        for r in rows: self.table.insert("","end", values=r, tags=(r[2],))
        self.table.tag_configure("Easy",   foreground=GREEN)
        self.table.tag_configure("Medium", foreground=ORANGE)
        self.table.tag_configure("Hard",   foreground="#f44336")

    def delete_row(self):
        sel = self.table.selection()
        if not sel: messagebox.showinfo("Info","Select a row first."); return
        name = self.table.item(sel[0])["values"][0]
        if messagebox.askyesno("Delete", f'Remove "{name}"?'):
            con = connect(); con.execute("DELETE FROM problems WHERE problem=?",(name,)); con.commit(); con.close()
            self.load_table()

    # ANALYTICS
    def _chart_tab(self, parent):
        self.cf = tk.Frame(parent, bg=BG); self.cf.pack(fill="both", expand=True)
        lbl(self.cf, "Switch to this tab to see your stats", fg=GREY, size=12).pack(pady=80)

    def load_charts(self):
        for w in self.cf.winfo_children(): w.destroy()
        con = connect(); df = pd.read_sql("SELECT * FROM problems", con); con.close()
        if df.empty:
            lbl(self.cf, "No problems yet. Keep grinding!", fg=GREY, size=13).pack(pady=100); return

        # calculate readiness score
        easy, medium, hard = (int((df["diff"]==d).sum()) for d in ["Easy","Medium","Hard"])
        weights  = np.array([easy, medium, hard])
        # easy=1 medium=2 hard=3 , harde problems give high score
        readiness = float(np.round(np.dot(weights,[1,2,3]) / (len(df)*3) * 100, 1))

        # statistics
        row = tk.Frame(self.cf, bg=BG); row.pack(fill="x", padx=14, pady=10)
        for text, val, col in [("Total",len(df),RED),("Easy",easy,GREEN),
                                ("Medium",medium,ORANGE),("Hard",hard,"#f44336"),
                                ("Readiness",f"{readiness}%",PURPLE)]:
            c = tk.Frame(row, bg=PANEL, padx=14, pady=10); c.pack(side="left", expand=True, fill="x", padx=4)
            tk.Label(c, text=str(val), font=("Segoe UI",18,"bold"), bg=PANEL, fg=col).pack()
            tk.Label(c, text=text,     font=("Segoe UI",8),          bg=PANEL, fg=GREY).pack()

        #charts 
        fig, axes = plt.subplots(1, 3, figsize=(12,3.5)); fig.patch.set_facecolor(BG)

        tc = df["topic"].value_counts()
        axes[0].barh(tc.index, tc.values, color=RED)
        axes[0].set_title("By Topic", color=WHITE, fontsize=10)

        nz = [(l,v,c) for l,v,c in zip(["Easy","Medium","Hard"],[easy,medium,hard],[GREEN,ORANGE,"#f44336"]) if v>0]
        if nz:
            ls, vs, cs = zip(*nz)
            axes[1].pie(vs, labels=ls, colors=cs, autopct="%1.0f%%", textprops={"color":WHITE,"fontsize":8})
        axes[1].set_title("Difficulty Split", color=WHITE, fontsize=10)

        cc = df["company"].value_counts().head(6)
        axes[2].bar(cc.index, cc.values, color=PURPLE)
        axes[2].set_title("Target Companies", color=WHITE, fontsize=10)
        axes[2].set_xticklabels(cc.index, rotation=30, ha="right")

        for ax in axes:
            ax.set_facecolor(PANEL); ax.tick_params(colors=WHITE, labelsize=7)
            for sp in ax.spines.values(): sp.set_visible(False)

        fig.tight_layout(pad=2)
        FigureCanvasTkAgg(fig, master=self.cf).get_tk_widget().pack(fill="both", expand=True, padx=10, pady=6)
        plt.close(fig)


if __name__ == "__main__":
    app = GrindMap()
    app.mainloop()
