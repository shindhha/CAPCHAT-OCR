"""Standalone, local viewer for saved OCR benchmark results."""
import argparse
import json
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from report_stats import summarize_files

COLUMNS = ("Condition", "Attempts", "Exact", "95% interval*", "Character", "Timed", "Median ms", "P95 ms")


def show_dashboard(root):
    root.title("CAPCHAT-OCR · Results Viewer")
    root.geometry("1140x660")
    frame = ttk.Frame(root, padding=12)
    frame.pack(fill="both", expand=True)
    notice = tk.StringVar(value="Open one or more saved JSON reports to compare conditions.")
    ttk.Label(frame, textvariable=notice, wraplength=1060).pack(anchor="w", pady=(6, 8))
    body = ttk.Frame(frame)
    body.pack(fill="both", expand=True)
    table = ttk.Treeview(body, columns=COLUMNS, show="headings", selectmode="browse")
    scroll = ttk.Scrollbar(body, orient="vertical", command=table.yview)
    table.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    table.pack(side="left", fill="both", expand=True)
    for i, column in enumerate(COLUMNS):
        table.heading(column, text=column)
        table.column(column, width=290 if i == 0 else 96, anchor="w" if i == 0 else "center")
    chart = tk.Canvas(frame, height=76, background="#eff4fa", highlightthickness=0)
    chart.pack(fill="x", pady=8)
    details = tk.StringVar(value="Select a condition to see its settings.")
    ttk.Label(frame, textvariable=details, wraplength=1060).pack(anchor="w")
    ttk.Label(frame, wraplength=1060, text=(
        "* Wilson 95% interval assumes independent attempts within a condition. "
        "Conditions may reuse images; interval overlap is not a test of their difference."
    )).pack(anchor="w", pady=(8, 0))

    summary = []

    def selected(_event=None):
        chart.delete("all")
        ids = table.selection()
        if not ids:
            return
        row = summary[int(ids[0])]
        left, right, y = 30, max(100, chart.winfo_width() - 34), 33
        low, high = row["wilson_95"]
        position = lambda rate: left + (right - left) * rate
        chart.create_line(left, y, right, y, fill="#94a3b8")
        chart.create_line(position(low), y, position(high), y, width=5, fill="#2563eb")
        x = position(row["exact_rate"])
        chart.create_oval(x-5, y-5, x+5, y+5, fill="#10284c", outline="")
        for tick in (0, .25, .5, .75, 1):
            chart.create_text(position(tick), y+17, text=f"{tick:.0%}", fill="#26394d")
        chart.create_text(left, 12, text="Exact match rate and 95% interval", anchor="w")
        settings = json.dumps(row["settings"], ensure_ascii=False, sort_keys=True)
        seed_preview = ", ".join(map(str, row["seeds"][:12]))
        if len(row["seeds"]) > 12:
            seed_preview += ", …"
        details.set(f"{row['source']}  Seeds: {seed_preview or 'not recorded'} · "
                    f"Duplicated images excluded: {row['duplicates']} · Settings: {settings}")

    table.bind("<<TreeviewSelect>>", selected)
    chart.bind("<Configure>", selected)

    def number(x):
        return "—" if x is None else f"{x:,.1f}"

    def open_reports():
        paths = filedialog.askopenfilenames(parent=root, title="Open saved results", filetypes=[("JSON", "*.json")])
        if not paths:
            return
        try:
            loaded = summarize_files(paths)
        except ValueError as error:
            messagebox.showerror("Could not load reports", str(error), parent=root)
            return
        summary[:] = loaded
        table.delete(*table.get_children())
        for i, row in enumerate(summary):
            low, high = row["wilson_95"]
            table.insert("", "end", iid=str(i), values=(
                row["condition"], f"{row['attempts']:,}", f"{row['exact_rate']:.1%}",
                f"{low:.1%}–{high:.1%}", f"{row['character_similarity']:.1%}",
                f"{row['timed']:,}", number(row["median_ms"]), number(row["p95_ms"]),
            ))
        count = sum(row["attempts"] for row in summary)
        missing = any(not row["verified_identifiers"] for row in summary)
        notice.set(f"{len(summary)} conditions, {count:,} counted attempts across conditions (not unique images)."
                   + (" Some reports lack image hashes; duplicate inputs cannot be checked there." if missing else ""))
        if summary:
            table.selection_set("0")
            selected()

    def export_summary():
        if not summary:
            return
        path = filedialog.asksaveasfilename(parent=root, defaultextension=".json", filetypes=[("JSON", "*.json")])
        if path:
            try:
                Path(path).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
            except OSError as error:
                messagebox.showerror("Could not save summary", str(error), parent=root)

    buttons = ttk.Frame(frame)
    buttons.pack(anchor="w", pady=(8, 0))
    ttk.Button(buttons, text="Open JSON reports…", command=open_reports).pack(side="left", padx=(0, 8))
    ttk.Button(buttons, text="Export summary…", command=export_summary).pack(side="left")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", metavar="OUTPUT", type=Path)
    parser.add_argument("reports", nargs="*")
    parser.add_argument("--smoke-gui", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.summary is not None:
        if not args.reports:
            parser.error("--summary requires at least one input report")
        args.summary.write_text(json.dumps(summarize_files(args.reports), indent=2) + "\n", encoding="utf-8")
        return
    root = tk.Tk()
    show_dashboard(root)
    if args.smoke_gui:
        root.update()
        root.destroy()
    else:
        root.mainloop()


if __name__ == "__main__":
    main()
