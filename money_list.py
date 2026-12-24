"""我的钱 Money List - a small offline program to plan where each month's money goes.

Data is saved only on this PC, in data.json next to this file.
Run: double-click "Money List.bat" (or: pythonw money_list.py)
"""
import json
import os
import datetime
import tkinter as tk
from tkinter import ttk, messagebox

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(HERE, "data.json")
FONT = ("Microsoft YaHei UI", 10)
FONT_B = ("Microsoft YaHei UI", 10, "bold")
FONT_BIG = ("Microsoft YaHei UI", 14, "bold")

COLORS = {"生活 Expense": "#5B8DEF", "还债 Debt": "#E5534B", "储蓄 Saving": "#3BB273",
          "投资 Invest": "#8E6BD8", "PTPTN 准备": "#F2A93B", "玩 Play": "#E86FB0",
          "旅行 Travel": "#2BB6C4", "还没分配 Unplanned": "#D0D0D0"}
PIE = 130  # pie size in pixels

TYPES = ["生活 Expense", "还债 Debt", "储蓄 Saving", "投资 Invest",
         "PTPTN 准备", "玩 Play", "旅行 Travel"]

DEFAULT_INCOME = 2000
DEFAULT_PLAN = [  # sample numbers only, change them in the app
    ("房租 Rent", "生活 Expense", 500),
    ("吃 Food", "生活 Expense", 500),
    ("交通 Transport", "生活 Expense", 100),
    ("贷款 Loan", "还债 Debt", 200),
    ("应急钱 Emergency", "储蓄 Saving", 200),
    ("投资 Invest", "投资 Invest", 200),
    ("购物 Shopping", "玩 Play", 100),
    ("旅行基金 Trip fund", "旅行 Travel", 100),
]


def this_month():
    return datetime.date.today().strftime("%Y-%m")


def shift_month(ym, n):
    y, m = map(int, ym.split("-"))
    m += n
    while m > 12:
        m -= 12
        y += 1
    while m < 1:
        m += 12
        y -= 1
    return f"{y:04d}-{m:02d}"


def money(x):
    return f"RM {x:,.2f}".replace(".00", "")


class Store:
    def __init__(self):
        self.data = {"months": {}}
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, encoding="utf-8") as f:
                self.data = json.load(f)
        self.data.setdefault("months", {})

    def save(self):
        tmp = DATA_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, DATA_FILE)

    def month(self, ym):
        """Return the month, creating it from the previous month (or the default plan)."""
        months = self.data["months"]
        if ym not in months:
            earlier = sorted(k for k in months if k < ym)
            if earlier:
                src = months[earlier[-1]]
                items = [dict(i, done=False) for i in src["items"]]
                income = src["income"]
            else:
                items = [{"name": n, "type": t, "amount": a, "done": False}
                         for n, t, a in DEFAULT_PLAN]
                income = DEFAULT_INCOME
            months[ym] = {"income": income, "items": items}
            self.save()
        return months[ym]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("我的钱 Money List")
        icon = os.path.join(HERE, "finance.ico")
        if os.path.exists(icon):
            self.iconbitmap(icon)  # same icon as the desktop "Finance" shortcut
        self.geometry("1100x800")
        self.minsize(760, 520)
        self.option_add("*Font", FONT)
        style = ttk.Style(self)
        style.configure("Treeview", rowheight=28, font=FONT)
        style.configure("Treeview.Heading", font=FONT_B)

        self.store = Store()
        self.ym = this_month()
        self.editing = None  # index of the item being edited

        self._build()
        self.refresh()

    # ---------- layout ----------
    def _build(self):
        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")
        ttk.Button(top, text="◀", width=3, command=lambda: self.go(-1)).pack(side="left")
        self.lbl_month = ttk.Label(top, font=FONT_BIG, width=10, anchor="center")
        self.lbl_month.pack(side="left", padx=6)
        ttk.Button(top, text="▶", width=3, command=lambda: self.go(1)).pack(side="left")
        ttk.Button(top, text="今天 This month", command=self.go_today).pack(side="left", padx=8)

        ttk.Label(top, text="收入 Income RM").pack(side="left", padx=(20, 4))
        self.var_income = tk.StringVar()
        e = ttk.Entry(top, textvariable=self.var_income, width=9)
        e.pack(side="left")
        e.bind("<Return>", lambda _e: self.set_income())
        e.bind("<FocusOut>", lambda _e: self.set_income())
        ttk.Button(top, text="💾 保存，之后的月份一样 Save & copy to later months",
                   command=self.apply_forward).pack(side="right")

        mid = ttk.Frame(self, padding=(10, 0))
        mid.pack(fill="both", expand=True)

        cols = ("done", "name", "type", "amount")
        self.tree = ttk.Treeview(mid, columns=cols, show="headings", selectmode="browse")
        for c, text, w, anchor in [("done", "✓", 40, "center"),
                                   ("name", "项目 Item", 260, "w"),
                                   ("type", "类别 Type", 150, "w"),
                                   ("amount", "金额 Amount", 110, "e")]:
            self.tree.heading(c, text=text)
            self.tree.column(c, width=w, anchor=anchor, stretch=(c == "name"))
        self.tree.tag_configure("done", foreground="#888888")
        sb = ttk.Scrollbar(mid, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        self.tree.bind("<Double-1>", self.on_double)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.bind("<Delete>", lambda _e: self.delete())

        side = ttk.Frame(mid, padding=(12, 0, 0, 0))
        side.pack(side="left", fill="y")
        ttk.Label(side, text="总结 Summary", font=FONT_B).pack(anchor="w")
        self.lbl_summary = tk.Label(side, justify="left", anchor="nw", font=FONT,
                                    width=30)
        self.lbl_summary.pack(anchor="w", pady=(4, 0))

        ttk.Label(side, text="比例 Pie chart", font=FONT_B).pack(anchor="w", pady=(10, 0))
        self.pie = tk.Canvas(side, width=PIE + 10, height=PIE + 10,
                             highlightthickness=0, bg=self.cget("bg"))
        self.pie.pack(anchor="w", pady=(4, 6))
        self.legend = tk.Frame(side)
        self.legend.pack(anchor="w")

        form = ttk.LabelFrame(self, text="加 / 改 Add or edit", padding=10)
        form.pack(fill="x", padx=10, pady=10, side="bottom", before=mid)
        ttk.Label(form, text="项目 Item").grid(row=0, column=0, sticky="w")
        ttk.Label(form, text="类别 Type").grid(row=0, column=1, sticky="w", padx=6)
        ttk.Label(form, text="金额 RM").grid(row=0, column=2, sticky="w")
        self.var_name = tk.StringVar()
        self.var_type = tk.StringVar(value=TYPES[0])
        self.var_amount = tk.StringVar()
        en = ttk.Entry(form, textvariable=self.var_name, width=30)
        en.grid(row=1, column=0, sticky="we")
        ttk.Combobox(form, textvariable=self.var_type, values=TYPES, width=16,
                     state="readonly").grid(row=1, column=1, padx=6)
        ea = ttk.Entry(form, textvariable=self.var_amount, width=10)
        ea.grid(row=1, column=2)
        for w in (en, ea):
            w.bind("<Return>", lambda _e: self.save_item())
        self.btn_save = ttk.Button(form, text="➕ 加 Add", command=self.save_item)
        self.btn_save.grid(row=1, column=3, padx=6)
        ttk.Button(form, text="清空 Clear", command=self.clear_form).grid(row=1, column=4)
        ttk.Button(form, text="🗑 删除 Delete", command=self.delete).grid(row=1, column=5, padx=6)
        ttk.Button(form, text="↑", width=3, command=lambda: self.move(-1)).grid(row=1, column=6)
        ttk.Button(form, text="↓", width=3, command=lambda: self.move(1)).grid(row=1, column=7)
        form.columnconfigure(0, weight=1)

        ttk.Label(self, text="双击 ✓ 那格 = 打勾已付/已存 (double-click ✓ to tick)   ·   "
                             "点一行 = 修改 (click a row to edit)   ·   "
                             "新的月份会自动复制上个月 (new month copies last month)",
                  foreground="#666").pack(pady=(0, 8), side="bottom", before=form)

    # ---------- data helpers ----------
    @property
    def cur(self):
        return self.store.month(self.ym)

    def go(self, n):
        self.ym = shift_month(self.ym, n)
        self.clear_form()
        self.refresh()

    def go_today(self):
        self.ym = this_month()
        self.clear_form()
        self.refresh()

    def set_income(self):
        try:
            v = float(self.var_income.get().replace(",", ""))
        except ValueError:
            self.var_income.set(f"{self.cur['income']:g}")
            return
        if v != self.cur["income"]:
            self.cur["income"] = v
            self.store.save()
            self.refresh()

    def selected_index(self):
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    # ---------- actions ----------
    def on_double(self, event):
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        if self.tree.identify_column(event.x) == "#1":
            item = self.cur["items"][int(iid)]
            item["done"] = not item.get("done")
            self.store.save()
            self.refresh(select=int(iid))

    def on_select(self, _e=None):
        i = self.selected_index()
        if i is None:
            return
        item = self.cur["items"][i]
        self.editing = i
        self.var_name.set(item["name"])
        self.var_type.set(item["type"])
        self.var_amount.set(f"{item['amount']:g}")
        self.btn_save.config(text="💾 保存 Save")

    def clear_form(self):
        self.editing = None
        self.var_name.set("")
        self.var_amount.set("")
        self.btn_save.config(text="➕ 加 Add")
        if self.tree.selection():
            self.tree.selection_remove(self.tree.selection())

    def save_item(self):
        name = self.var_name.get().strip()
        if not name:
            messagebox.showwarning("Money List", "请写项目名字 Please type an item name.")
            return
        try:
            amount = float(self.var_amount.get().replace(",", "").replace("RM", ""))
        except ValueError:
            messagebox.showwarning("Money List", "金额要是数字 Amount must be a number.")
            return
        items = self.cur["items"]
        if self.editing is not None and self.editing < len(items):
            items[self.editing].update(name=name, type=self.var_type.get(), amount=amount)
        else:
            items.append({"name": name, "type": self.var_type.get(),
                          "amount": amount, "done": False})
        self.store.save()
        self.clear_form()
        self.refresh()

    def delete(self):
        i = self.selected_index()
        if i is None:
            return
        name = self.cur["items"][i]["name"]
        if messagebox.askyesno("Money List", f"删除 Delete \"{name}\"?"):
            del self.cur["items"][i]
            self.store.save()
            self.clear_form()
            self.refresh()

    def apply_forward(self):
        """Save this month and make every LATER month the same. Earlier months are never touched."""
        self.set_income()
        cur = self.cur
        later = sorted(k for k in self.store.data["months"] if k > self.ym)
        if later:
            msg = (f"把 {self.ym} 的清单复制到之后的 {len(later)} 个月份？\n"
                   f"({later[0]} 到 {later[-1]})\n\n"
                   f"之前的月份不会改。之后月份的打勾会重设。\n"
                   f"Copy this list to {len(later)} later month(s)? Earlier months stay unchanged.")
            if not messagebox.askyesno("Money List", msg):
                return
        for k in later:
            self.store.data["months"][k] = {
                "income": cur["income"],
                "items": [dict(i, done=False) for i in cur["items"]],
            }
        self.store.save()
        messagebox.showinfo("Money List",
                            f"✔ 已保存 Saved {self.ym}。\n"
                            "之后的月份都会跟这个月一样 Later months now match this month.")

    def move(self, d):
        i = self.selected_index()
        items = self.cur["items"]
        if i is None or not 0 <= i + d < len(items):
            return
        items[i], items[i + d] = items[i + d], items[i]
        self.store.save()
        self.refresh(select=i + d)

    # ---------- draw ----------
    def refresh(self, select=None):
        m = self.cur
        self.lbl_month.config(text=self.ym)
        self.var_income.set(f"{m['income']:g}")
        self.tree.delete(*self.tree.get_children())
        for i, it in enumerate(m["items"]):
            self.tree.insert("", "end", iid=str(i),
                             values=("✅" if it.get("done") else "⬜", it["name"],
                                     it["type"], money(it["amount"])),
                             tags=("done",) if it.get("done") else ())
        if select is not None:
            self.tree.selection_set(str(select))

        income = m["income"]
        total = sum(it["amount"] for it in m["items"])
        done = sum(it["amount"] for it in m["items"] if it.get("done"))
        left = income - total
        lines = [f"收入 Income:   {money(income)}",
                 f"已分配 Planned: {money(total)}"]
        if left > 0:
            lines.append(f"还没分配 Unplanned: {money(left)}")
        elif left < 0:
            lines.append(f"⚠ 超出 Over by: {money(-left)}")
        else:
            lines.append("✔ 刚好分完 All planned")
        future = sum(it["amount"] for it in m["items"]
                     if it["type"] in ("储蓄 Saving", "投资 Invest", "PTPTN 准备"))
        if income:
            lines += [f"未来的你 Future you: {future / income * 100:.0f}%"]
        lines += [f"已完成 Done:  {money(done)}",
                  f"还没做 To do: {money(total - done)}"]
        self.draw_pie(m)
        self.lbl_summary.config(text="\n".join(lines),
                                fg="#b00020" if left < 0 else "#222222")


    def draw_pie(self, m):
        """Small pie: each type's share of income (grey = not planned yet)."""
        self.pie.delete("all")
        for w in self.legend.winfo_children():
            w.destroy()
        parts = []
        for t in TYPES:
            v = sum(it["amount"] for it in m["items"] if it["type"] == t)
            if v > 0:
                parts.append((t, v))
        total = sum(v for _t, v in parts)
        left = m["income"] - total
        if left > 0:
            parts.append(("还没分配 Unplanned", left))
        whole = sum(v for _t, v in parts)
        x0, y0, x1, y1 = 5, 5, PIE + 5, PIE + 5
        if whole <= 0:
            self.pie.create_oval(x0, y0, x1, y1, outline="#bbb")
            self.pie.create_text((x0 + x1) / 2, (y0 + y1) / 2, text="没有资料 No data", fill="#888")
            return
        start = 90.0
        for t, v in parts:
            extent = v / whole * 360
            if extent >= 359.99:  # a single slice: draw a full circle
                self.pie.create_oval(x0, y0, x1, y1, fill=COLORS[t], outline="white")
            else:
                self.pie.create_arc(x0, y0, x1, y1, start=start, extent=-extent,
                                    fill=COLORS[t], outline="white", width=2)
            start -= extent
        for t, v in parts:
            row = tk.Frame(self.legend)
            row.pack(anchor="w")
            tk.Label(row, text="■", fg=COLORS[t], font=FONT_B).pack(side="left")
            tk.Label(row, text=f"{t}  {money(v)}  ({v / whole * 100:.0f}%)").pack(side="left")


if __name__ == "__main__":
    App().mainloop()
