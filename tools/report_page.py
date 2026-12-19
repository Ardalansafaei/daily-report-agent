# Self-contained RTL HTML pages for daily and multi-day QA reports.
# Numbers and sentences come from the same data as the text report.
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

from send_report import attachment_filename

UI = {
    "kicker": "QA اقامتگاه",
    "indexTitle": "گزارش‌ها",
    "indexLead": "صفحه‌های ساخته‌شده روی همین رایانه",
    "indexEmpty": "هنوز گزارشی ساخته نشده است.",
    "back": "فهرست گزارش‌ها",
    "pdf": "خروجی PDF",
    "telegram": "ارسال به تلگرام",
    "telegramSending": "در حال ارسال...",
    "telegramSent": "به تلگرام ارسال شد",
    "telegramFailed": "ارسال نشد",
    "givenName": "نام",
    "familyName": "نام خانوادگی",
    "username": "نام کاربری",
    "email": "ایمیل",
    "userId": "شناسه",
    "searchLabel": "جستجو",
    "searchPlaceholder": "عنوان، مسیر یا شماره",
    "filterEmpty": "در این بخش چیزی با این جستجو پیدا نشد.",
    "colTitle": "عنوان",
    "colCategory": "دسته",
    "colDocument": "سند",
    "colName": "نام",
    "colEndpoint": "اندپوینت",
    "colIid": "شماره",
    "colDay": "روز",
    "colDate": "تاریخ",
    "colDocNotes": "نظر سند",
    "colApiNotes": "نظر API",
    "colCreated": "ثبت‌شده",
    "colChecked": "بررسی‌شده",
    "noData": "بدون داده",
    "kindDay": "روزانه",
    "kindWeek": "هفتگی",
    "kindMonth": "ماهانه",
    "kindRange": "بازه",
}

STYLES = """
:root {
  --bg: #e7eefb;
  --card: #ffffff;
  --ink: #142033;
  --muted: #53657f;
  --line: #d3e0f2;
  --accent: #0c8f78;
  --docs: #0c8f78;
  --apis: #2563eb;
  --created: #e08a00;
  --checked: #e11d48;
  --doc-soft: #dff8f3;
  --api-soft: #e5edff;
  --created-soft: #fff3d8;
  --checked-soft: #ffe6ec;
  --shadow: 0 12px 32px rgba(20, 52, 110, .1);
}
* { box-sizing: border-box; }
html { color-scheme: light; }
body {
  margin: 0;
  background:
    radial-gradient(880px 420px at 100% -12%, rgba(12, 143, 120, .22), transparent 58%),
    radial-gradient(760px 380px at 0% -8%, rgba(37, 99, 235, .18), transparent 52%),
    var(--bg);
  color: var(--ink);
  font-family: Tahoma, "Segoe UI", sans-serif;
  font-size: 16px;
  line-height: 1.7;
}
.page { width: min(1080px, calc(100% - 2rem)); margin: 1.25rem auto 3rem; }
.mast, .stat, .table-wrap, .entry {
  background: var(--card);
  border: 1px solid var(--line);
  box-shadow: var(--shadow);
}
.mast {
  background: linear-gradient(128deg, #087a68 0%, #1d4ed8 62%, #6d28d9 130%);
  color: #fff;
  border: none;
  border-radius: 22px;
  padding: 1.25rem 1.4rem 1.15rem;
}
.mast-top { display: flex; justify-content: space-between; align-items: center; gap: 1rem; }
.mast-actions { display: flex; align-items: center; gap: .5rem; }
.kicker {
  margin: 0;
  color: #d8fff6;
  font-size: .78rem;
  font-weight: 700;
}
.pdf-btn {
  display: inline-flex; align-items: center; text-decoration: none; cursor: pointer;
  background: #fff; color: #1d4ed8; font: inherit; font-size: .9rem; font-weight: 700;
  border: 0; border-radius: 999px; padding: .45rem 1rem;
  box-shadow: 0 8px 18px rgba(8, 20, 48, .22);
}
.pdf-btn:hover { background: #f4f7ff; }
.tg-btn { background: #229ed9; color: #fff; }
.tg-btn:hover { background: #1b8ec4; }
.tg-btn:disabled { opacity: .7; cursor: wait; }
.who {
  display: flex; align-items: center; gap: .85rem;
  margin-top: .9rem; padding: .75rem .9rem;
  background: rgba(255,255,255,.16); border-radius: 16px;
}
.who img { width: 56px; height: 56px; border-radius: 50%; object-fit: cover; background: #fff; }
.who-grid { display: grid; grid-template-columns: auto auto; gap: .15rem 1.2rem; }
.who-item { display: flex; gap: .4rem; align-items: baseline; }
.who-label { color: rgba(255,255,255,.75); font-size: .78rem; }
.who-value { font-weight: 700; }
.who a { color: #fff; }
.mast h1, .mast .when { color: #fff; }
h1 { margin: .25rem 0 .1rem; font-size: 1.7rem; line-height: 1.35; font-weight: 700; }
h2 { margin: 0 0 .55rem; font-size: 1.12rem; display: flex; align-items: center; gap: .5rem; }
.when { margin: 0; font-size: 1.05rem; font-variant-numeric: tabular-nums; }
.meta-line { margin: .15rem 0 0; color: var(--muted); }
.mast .meta-line { color: rgba(255,255,255,.88); }
.index-link {
  color: #fff; text-decoration: none; font-size: .85rem;
  border: 1px solid rgba(255,255,255,.5); border-radius: 999px; padding: .38rem .75rem;
}
.index-link:hover { background: rgba(255,255,255,.14); }
.cats { display: flex; flex-wrap: wrap; gap: .45rem; list-style: none; padding: 0; margin: .9rem 0 0; }
.cat { border-radius: 999px; padding: .28rem .75rem; font-size: .9rem; background: rgba(255,255,255,.16); color: #fff; border: 0; }
.cat.tone-api { background: rgba(255,255,255,.28); }
.cat.tone-doc { background: rgba(255,255,255,.16); }
.jump {
  position: sticky; top: 0; z-index: 3;
  display: flex; flex-wrap: wrap; gap: .4rem;
  margin: 1rem 0 .25rem; padding: .55rem 0;
  background: rgba(231, 238, 251, .94);
}
.jump a {
  text-decoration: none; color: var(--ink); background: var(--card);
  border: 1px solid var(--line); border-radius: 999px;
  padding: .32rem .75rem; font-size: .85rem;
}
.jump a:hover { border-color: var(--accent); color: var(--accent); }
.block { margin-top: 1.2rem; scroll-margin-top: 3.4rem; }
.mark { width: .5rem; height: 1.05rem; border-radius: 99px; background: var(--accent); display: inline-block; }
.mark.tone-docs { background: var(--docs); }
.mark.tone-apis { background: var(--apis); }
.mark.tone-created { background: var(--created); }
.mark.tone-checked { background: var(--checked); }
.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: .75rem; }
.stat {
  display: flex; flex-direction: column; gap: .1rem;
  text-decoration: none; color: inherit; border-radius: 16px;
  padding: .9rem 1rem 1rem; border-block-end: 3px solid var(--accent);
}
.stat.tone-docs { background: linear-gradient(180deg, var(--doc-soft), #fff 68%); border-block-end-color: var(--docs); }
.stat.tone-apis { background: linear-gradient(180deg, var(--api-soft), #fff 68%); border-block-end-color: var(--apis); }
.stat.tone-created { background: linear-gradient(180deg, var(--created-soft), #fff 68%); border-block-end-color: var(--created); }
.stat.tone-checked { background: linear-gradient(180deg, var(--checked-soft), #fff 68%); border-block-end-color: var(--checked); }
.stat.tone-docs .stat-value { color: var(--docs); }
.stat.tone-apis .stat-value { color: var(--apis); }
.stat.tone-created .stat-value { color: var(--created); }
.stat.tone-checked .stat-value { color: var(--checked); }
.stat-label { color: var(--muted); font-size: .85rem; }
.stat-value { font-size: 2rem; font-weight: 700; line-height: 1.15; font-variant-numeric: tabular-nums; }
.stat-detail { color: var(--muted); font-size: .82rem; }
.total { margin: 0 0 .7rem; color: var(--muted); }
.empty {
  margin: 0; padding: .8rem 1rem; background: var(--card);
  border: 1px dashed var(--line); border-radius: 12px; color: var(--muted);
}
.search { display: flex; align-items: center; gap: .6rem; margin: 1.1rem 0 .15rem; }
.search label { color: var(--muted); font-size: .85rem; }
.search input {
  flex: 1; font: inherit; color: inherit; background: var(--card);
  border: 1px solid var(--line); border-radius: 10px; padding: .45rem .7rem;
}
.table-wrap { overflow-x: auto; border-radius: 14px; }
table { width: 100%; border-collapse: collapse; min-width: 680px; }
th, td { padding: .55rem .75rem; text-align: start; vertical-align: middle; border-bottom: 1px solid var(--line); }
th { font-size: .78rem; color: #3d5270; background: #e7f0fc; font-weight: 700; }
tr:last-child td { border-bottom: 0; }
tbody tr:hover td { background: #f3f7fd; }
td.num, th.num { font-variant-numeric: tabular-nums; white-space: nowrap; }
.date { color: var(--muted); font-variant-numeric: tabular-nums; white-space: nowrap; }
.day-name { font-weight: 700; }
.bar { display: block; height: 4px; margin-top: .3rem; background: #d7e4f6; border-radius: 99px; overflow: hidden; max-width: 7.5rem; }
.bar > span { display: block; height: 100%; background: var(--accent); }
tr.missing td { color: var(--muted); }
code {
  font-family: Consolas, "Cascadia Mono", monospace;
  font-size: .86em; direction: ltr; unicode-bidi: isolate;
}
.endpoint { white-space: nowrap; }
.verb, .pill {
  display: inline-block; border-radius: 999px; font-size: .72rem; font-weight: 700;
  padding: .08rem .45rem; line-height: 1.6;
}
.verb { min-width: 3.6rem; text-align: center; margin-inline-end: .4rem; letter-spacing: .03em; }
.verb.get { background: #e5f4ea; color: #146c3a; }
.verb.post { background: #e7f0fa; color: #1d4e89; }
.verb.put { background: #fbf3e4; color: #8a5a12; }
.verb.patch { background: #f3eefe; color: #5b3d8a; }
.verb.delete { background: #f8e9ec; color: #8d3b4a; }
.verb.other { background: #f0ece6; color: #5c564e; }
.pill.open { background: #e5f4ea; color: #146c3a; }
.pill.closed { background: #f0ece6; color: #5c564e; }
.pill.unknown { background: #fbf3e4; color: #8a5a12; }
.filter-empty { color: var(--muted); font-size: .9rem; margin: .5rem .2rem; }
.source { margin: 1.4rem 0 0; color: var(--muted); font-size: .82rem; }
.entries { display: grid; gap: .6rem; margin-top: 1rem; }
.entry {
  display: flex; align-items: center; gap: .8rem; text-decoration: none;
  color: inherit; border-radius: 14px; padding: .85rem 1rem;
}
.entry:hover { border-color: var(--accent); }
.kind { font-size: .75rem; font-weight: 700; border-radius: 999px; padding: .12rem .6rem; background: var(--doc-soft); color: var(--docs); }
.kind.tone-week { background: var(--api-soft); color: var(--apis); }
.kind.tone-month { background: var(--created-soft); color: var(--created); }
.kind.tone-range { background: var(--checked-soft); color: var(--checked); }
.entry-label { font-variant-numeric: tabular-nums; }
a:focus-visible, button:focus-visible, input:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
::selection { background: #cfe0ff; }
@media (prefers-reduced-motion: no-preference) { html { scroll-behavior: smooth; } }
@page { size: A4; margin: 12mm; }
@media print {
  * { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  body { background: white; }
  .pdf-btn, .tg-btn, .jump, .search, .index-link { display: none !important; }
  .who { background: #e7f6f2 !important; color: #142033 !important; }
  .who-label, .who-value, .who a { color: #142033 !important; }
  .page { width: auto; margin: 0; }
  .mast, .stat, .table-wrap, .entry { box-shadow: none; }
  table { min-width: 0; }
  .endpoint { white-space: normal; }
}
"""

SCRIPT = """
(function () {
  var reportFile = (location.pathname.split("/").pop() || "report.html").replace(/\\.html$/i, ".pdf");
  var pdf = document.querySelector("[data-pdf]");
  if (pdf) pdf.setAttribute("href", reportFile);
  var telegram = document.querySelector("[data-telegram]");
  if (telegram) {
    telegram.addEventListener("click", function () {
      telegram.disabled = true;
      telegram.textContent = telegram.getAttribute("data-sending");
      fetch("/api/send-telegram", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ file: reportFile })
      }).then(function (res) { return res.json().then(function (data) { return { ok: res.ok && data.ok, error: data.error }; }); })
        .then(function (data) {
          telegram.disabled = false;
          telegram.textContent = data.ok ? telegram.getAttribute("data-sent") : (data.error || telegram.getAttribute("data-failed"));
        })
        .catch(function () {
          telegram.disabled = false;
          telegram.textContent = telegram.getAttribute("data-failed");
        });
    });
  }
  var input = document.querySelector("[data-search]");
  if (!input) return;
  input.addEventListener("input", function () {
    var q = input.value.trim().toLowerCase();
    document.querySelectorAll("[data-filter] tbody tr").forEach(function (row) {
      var text = (row.textContent || "").toLowerCase();
      row.hidden = !!q && text.indexOf(q) === -1;
    });
    document.querySelectorAll("[data-filter-wrap]").forEach(function (wrap) {
      var rows = wrap.querySelectorAll("tbody tr");
      var visible = 0;
      for (var i = 0; i < rows.length; i++) if (!rows[i].hidden) visible += 1;
      var note = wrap.querySelector("[data-filter-empty]");
      if (note) note.hidden = !(q && rows.length && visible === 0);
    });
  });
})();
"""


def e(value):
    import html
    return html.escape("" if value is None else str(value), quote=True)


def default_config():
    return Path(__file__).resolve().parent.parent / "config" / "report-config.json"


def as_list(value):
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def category_order(cfg):
    order = {}
    for index, item in enumerate(cfg.get("categories") or []):
        order[item["label"]] = index
    order[cfg["labels"]["categoryOther"]] = len(order)
    return order


def state_label(labels, state):
    if state == "closed":
        return labels["closed"]
    if state == "opened":
        return labels["open"]
    if state:
        return state
    return labels["unknown"]


def cat_of(item, labels):
    return item.get("category") or labels["categoryOther"]


def sorted_groups(groups, order):
    return sorted(groups.items(), key=lambda item: (-item[1], order.get(item[0], 99)))


def group_count(items, labels):
    groups = {}
    for item in items:
        label = cat_of(item, labels)
        groups[label] = groups.get(label, 0) + 1
    return groups


def category_line_items(docs, apis, labels, order):
    items = []
    for label, count in sorted_groups(group_count(apis, labels), order):
        if count <= 0:
            continue
        text = labels["categoryApiLine"].replace("{n}", str(count)).replace("{cat}", label)
        items.append({"text": text, "tone": "api"})
    for label, count in sorted_groups(group_count(docs, labels), order):
        if count <= 0:
            continue
        text = labels["categoryDocLine"].replace("{n}", str(count)).replace("{cat}", label)
        items.append({"text": text, "tone": "doc"})
    tpl = labels.get("apiDocTestedLine")
    if tpl:
        seen_docs = set()
        for item in sorted(apis, key=lambda row: (-int(row.get("notes") or 0), row.get("service") or "")):
            dt = (item.get("doc_title") or "").strip()
            if dt and dt not in seen_docs:
                seen_docs.add(dt)
                items.append({"text": tpl.replace("{doc}", dt), "tone": "api"})
    return items


def summary_items(labels, doc_count, doc_notes, api_count, api_notes, created_count, checked_count):
    items = []
    if doc_count:
        items.append({
            "href": "#docs",
            "tone": "docs",
            "label": labels["summaryDocs"],
            "value": doc_count,
            "detail": str(doc_count) + " " + labels["documents"] + " - " + str(doc_notes) + " " + labels["comments"],
        })
    if api_count:
        items.append({
            "href": "#apis",
            "tone": "apis",
            "label": labels["summaryApis"],
            "value": api_count,
            "detail": str(api_count) + " " + labels["endpoints"] + " - " + str(api_notes) + " " + labels["comments"],
        })
    if created_count:
        items.append({
            "href": "#created",
            "tone": "created",
            "label": labels["summaryCreated"],
            "value": created_count,
            "detail": str(created_count) + " " + labels["issues"],
        })
    if checked_count:
        items.append({
            "href": "#checked",
            "tone": "checked",
            "label": labels["summaryChecked"],
            "value": checked_count,
            "detail": str(checked_count) + " " + labels["issues"],
        })
    return items


def build_sections(labels, docs, apis, created, checked):
    doc_notes = sum(int(item["notes"]) for item in docs)
    api_notes = sum(int(item["notes"]) for item in apis)
    doc_rows = [{
        "title": item.get("title") or "",
        "category": cat_of(item, labels),
        "notes": int(item["notes"]),
    } for item in sorted(docs, key=lambda row: (-int(row["notes"]), row.get("title") or ""))]
    api_rows = [{
        "name": item.get("service") or item.get("path") or labels["unknown"],
        "category": cat_of(item, labels),
        "doc_title": item.get("doc_title") or "",
        "method": item.get("method") or "",
        "path": item.get("path") or "",
        "notes": int(item["notes"]),
    } for item in sorted(apis, key=lambda row: (-int(row["notes"]), row.get("service") or ""))]
    created_rows = [{
        "iid": int(item["iid"]),
        "title": item.get("title") or "",
    } for item in sorted(created, key=lambda row: int(row["iid"]))]
    checked_rows = [{
        "iid": int(item["iid"]),
        "title": item.get("title") or "",
        "state": item.get("state") or "",
        "state_label": state_label(labels, item.get("state") or ""),
    } for item in sorted(checked, key=lambda row: int(row["iid"]))]

    def total_pair(count, noun, notes=None):
        if not count:
            return None
        text = labels["total"] + ": " + str(count) + " " + noun
        if notes is not None:
            text += " - " + str(notes) + " " + labels["comments"]
        return text

    return [
        {"id": "docs", "tone": "docs", "title": labels["section1"], "kind": "docs",
         "total": total_pair(len(docs), labels["documents"], doc_notes), "rows": doc_rows},
        {"id": "apis", "tone": "apis", "title": labels["section2"], "kind": "apis",
         "total": total_pair(len(apis), labels["endpoints"], api_notes), "rows": api_rows},
        {"id": "created", "tone": "created", "title": labels["section3"], "kind": "created",
         "total": total_pair(len(created), labels["issues"]), "rows": created_rows},
        {"id": "checked", "tone": "checked", "title": labels["section4"], "kind": "checked",
         "total": total_pair(len(checked), labels["issues"]), "rows": checked_rows},
    ]


def assemble(labels, title, doc_title, when, lines_before, docs, apis, created, checked, order, per_day, source):
    doc_notes = sum(int(item["notes"]) for item in docs)
    api_notes = sum(int(item["notes"]) for item in apis)
    return {
        "doc_title": doc_title,
        "title": title,
        "when": when,
        "lines_before": lines_before,
        "category_lines": category_line_items(docs, apis, labels, order),
        "summary_title": labels["summary"],
        "summary": summary_items(labels, len(docs), doc_notes, len(apis), api_notes, len(created), len(checked)),
        "empty_label": labels["empty"],
        "per_day_title": labels["summaryPerDay"],
        "per_day": per_day,
        "sections": build_sections(labels, docs, apis, created, checked),
        "source": source,
        "nav": {
            "docs": labels["summaryDocs"],
            "apis": labels["summaryApis"],
            "created": labels["summaryCreated"],
            "checked": labels["summaryChecked"],
        },
        "labels": labels,
    }


def model_for_day(payload, cfg):
    labels = cfg["labels"]
    docs = [{
        "title": row.get("title") or "",
        "category": row.get("category") or labels["categoryOther"],
        "notes": int(row.get("noteCount") or 0),
    } for row in as_list(payload.get("documents"))]
    apis = [{
        "method": row.get("method") or "",
        "path": row.get("path") or "",
        "service": row.get("service") or "",
        "category": row.get("category") or labels["categoryOther"],
        "doc_title": row.get("docTitle") or row.get("doc_title") or "",
        "notes": int(row.get("noteCount") or 0),
    } for row in as_list(payload.get("endpoints"))]
    created = [{
        "iid": int(row.get("iid") or 0),
        "title": row.get("title") or "",
        "state": row.get("state") or "",
    } for row in as_list(payload.get("created"))]
    checked = [{
        "iid": int(row.get("iid") or 0),
        "title": row.get("title") or "",
        "state": row.get("state") or "",
    } for row in as_list(payload.get("checked"))]
    date = payload.get("date") or ""
    window = labels["windowLine"].replace("{from}", payload.get("windowFrom") or "").replace("{to}", payload.get("windowTo") or "")
    model = assemble(
        labels=labels,
        title=labels["reportTitle"],
        doc_title=labels["reportTitle"] + " - " + date,
        when=date,
        lines_before=[window],
        docs=docs,
        apis=apis,
        created=created,
        checked=checked,
        order=category_order(cfg),
        per_day=None,
        source=labels["sourceLine"],
    )
    model["profile"] = profile_from(payload.get("user")) or load_saved_profile()
    model["pdf_name"] = attachment_filename(model["profile"], "روزانه", date)
    return model


def iter_days(start, end):
    day = start
    while day <= end:
        yield day
        day += timedelta(days=1)


def per_day_rows(labels, start, end, stored_set, stats):
    weekdays = labels.get("weekdayNames") or {}
    rows = []
    for day in iter_days(start, end):
        key = day.strftime("%Y-%m-%d")
        name = weekdays.get(str(day.weekday())) or labels["unknown"]
        if key not in stored_set:
            rows.append({"name": name, "date": key, "no_data": True})
            continue
        row = (stats or {}).get(key) or {}
        counts = {
            "docs": int(row.get("docs") or 0),
            "doc_notes": int(row.get("docNotes") or 0),
            "apis": int(row.get("apis") or 0),
            "api_notes": int(row.get("apiNotes") or 0),
            "created": int(row.get("created") or 0),
            "checked": int(row.get("checked") or 0),
        }
        if not (counts["docs"] or counts["apis"] or counts["created"] or counts["checked"]):
            continue
        counts.update({"name": name, "date": key, "no_data": False})
        rows.append(counts)
    return rows


def model_for_range(labels, kind, start_s, end_s, clocks, missing, docs, apis, created, checked,
                    stats, stored_set, span_days, start, end, order):
    titles = {"week": labels["weekTitle"], "month": labels["monthTitle"], "range": labels["rangeTitle"]}
    title = titles.get(kind, labels["rangeTitle"])
    lines = [labels["rangeDays"].replace("{from}", start_s).replace("{to}", end_s)]
    if len(clocks) == 1:
        clock_from, clock_to = next(iter(clocks))
        lines.append(labels["rangeHours"].replace("{from}", clock_from).replace("{to}", clock_to))
    if missing:
        lines.append(labels["missingDays"].replace("{days}", ", ".join(missing)))
    doc_list = list(docs.values())
    api_list = list(apis.values())
    created_list = [{"iid": iid, "title": item.get("title") or "", "state": item.get("state") or ""} for iid, item in created.items()]
    checked_list = [{"iid": iid, "title": item.get("title") or "", "state": item.get("state") or ""} for iid, item in checked.items()]
    per_day = None
    if span_days > 1:
        per_day = per_day_rows(labels, start, end, stored_set, stats)
    model = assemble(
        labels=labels,
        title=title,
        doc_title=title + " - " + start_s + " " + end_s,
        when=start_s + " — " + end_s,
        lines_before=lines,
        docs=doc_list,
        apis=api_list,
        created=created_list,
        checked=checked_list,
        order=order,
        per_day=per_day,
        source=labels["sourceDb"],
    )
    model["profile"] = load_saved_profile()
    kind_label = {"week": "هفتگی", "month": "ماهانه"}.get(kind, "بازه")
    model["pdf_name"] = attachment_filename(model["profile"], kind_label, start_s + "_" + end_s)
    return model


def shell(title, body, with_script=True):
    script = "<script>" + SCRIPT + "</script>" if with_script else ""
    return (
        "<!DOCTYPE html>\n"
        '<html lang="fa" dir="rtl">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="robots" content="noindex">\n'
        "<title>" + e(title) + "</title>\n"
        "<style>\n" + STYLES + "\n</style>\n"
        "</head>\n<body>\n<main class=\"page\">\n"
        + body +
        "\n</main>\n" + script + "\n</body>\n</html>\n"
    )


def render_cats(lines):
    if not lines:
        return ""
    items = "".join(
        '<li class="cat tone-' + e(line["tone"]) + '">' + e(line["text"]) + "</li>"
        for line in lines
    )
    return '<ul class="cats">' + items + "</ul>"


def split_person_name(full):
    parts = [part for part in (full or "").replace(".", " ").split() if part]
    if len(parts) >= 2:
        return " ".join(parts[:-1]), parts[-1]
    return (full or "").strip(), ""


def profile_from(raw):
    if not isinstance(raw, dict):
        return None
    given, family = split_person_name(raw.get("name") or "")
    profile = {
        "given": given,
        "family": family,
        "username": raw.get("username") or "",
        "email": raw.get("email") or raw.get("public_email") or "",
        "id": raw.get("id") or "",
        "webUrl": raw.get("webUrl") or raw.get("web_url") or "",
        "avatarUrl": raw.get("avatarUrl") or raw.get("avatar_url") or "",
    }
    if not any((profile["given"], profile["family"], profile["username"])):
        return None
    return profile


def load_saved_profile():
    path = Path(__file__).resolve().parent.parent / ".data" / "profile.json"
    if not path.is_file():
        return None
    try:
        return profile_from(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError):
        return None


def render_profile(profile):
    if not profile:
        return ""
    avatar = ""
    if profile.get("avatarUrl"):
        avatar = '<img src="' + e(profile["avatarUrl"]) + '" alt="">'
    rows = []
    for label, value in (
        (UI["givenName"], profile.get("given")),
        (UI["familyName"], profile.get("family")),
        (UI["username"], profile.get("username")),
        (UI["email"], profile.get("email")),
        (UI["userId"], profile.get("id")),
    ):
        if value in (None, ""):
            continue
        shown = e(value)
        if label == UI["username"] and profile.get("webUrl"):
            shown = '<a href="' + e(profile["webUrl"]) + '" dir="ltr">' + shown + "</a>"
        elif label in (UI["username"], UI["email"], UI["userId"]):
            shown = '<span dir="ltr">' + shown + "</span>"
        rows.append('<div class="who-item"><span class="who-label">' + e(label) + '</span><strong class="who-value">' + shown + "</strong></div>")
    if not rows and not avatar:
        return ""
    return '<div class="who">' + avatar + '<div class="who-grid">' + "".join(rows) + "</div></div>"


def render_header(model):
    meta = "".join('<p class="meta-line">' + e(line) + "</p>" for line in model["lines_before"])
    when = '<p class="when" dir="ltr">' + e(model["when"]) + "</p>" if model["when"] else ""
    return (
        '<header class="mast">'
        '<div class="mast-top"><p class="kicker">' + e(UI["kicker"]) + "</p>"
        '<div class="mast-actions">'
        '<a class="pdf-btn" data-pdf href="#" download="' + e(model.get("pdf_name") or "report.pdf") + '">' + e(UI["pdf"]) + "</a>"
        '<button type="button" class="pdf-btn tg-btn" data-telegram'
        ' data-sending="' + e(UI["telegramSending"]) + '"'
        ' data-sent="' + e(UI["telegramSent"]) + '"'
        ' data-failed="' + e(UI["telegramFailed"]) + '">'
        + e(UI["telegram"]) + "</button>"
        '<a class="index-link" href="index.html">' + e(UI["back"]) + "</a></div></div>"
        + render_profile(model.get("profile"))
        + "<h1>" + e(model["title"]) + "</h1>"
        + when + meta + render_cats(model["category_lines"]) +
        "</header>"
    )


def render_nav(model):
    links = [('<a href="#summary">' + e(model["summary_title"]) + "</a>")]
    if model["per_day"] is not None:
        links.append('<a href="#days">' + e(model["per_day_title"]) + "</a>")
    for section in model["sections"]:
        links.append('<a href="#' + e(section["id"]) + '">' + e(model["nav"][section["id"]]) + "</a>")
    return '<nav class="jump">' + "".join(links) + "</nav>"


def render_summary(model):
    if not model["summary"]:
        body = '<p class="empty">' + e(model["empty_label"]) + "</p>"
    else:
        cards = []
        for item in model["summary"]:
            cards.append(
                '<a class="stat tone-' + e(item["tone"]) + '" href="' + e(item["href"]) + '">'
                '<span class="stat-label">' + e(item["label"]) + "</span>"
                '<span class="stat-value">' + str(int(item["value"])) + "</span>"
                '<span class="stat-detail">' + e(item["detail"]) + "</span></a>"
            )
        body = '<div class="stats">' + "".join(cards) + "</div>"
    return '<section class="block" id="summary"><h2>' + e(model["summary_title"]) + "</h2>" + body + "</section>"


def num_cell(value):
    number = int(value or 0)
    if number <= 0:
        return "<td></td>"
    return '<td class="num">' + str(number) + "</td>"


def activity(row):
    return int(row["docs"]) + int(row["apis"]) + int(row["created"]) + int(row["checked"])


def render_per_day(model):
    rows = model["per_day"]
    if rows is None:
        return ""
    labels = model["labels"]
    if not rows:
        body = '<p class="empty">' + e(model["empty_label"]) + "</p>"
    else:
        peak = max((activity(row) for row in rows if not row["no_data"]), default=0)
        body_rows = []
        for row in rows:
            if row["no_data"]:
                body_rows.append(
                    '<tr class="missing"><td><div class="day-name">' + e(row["name"]) + "</div></td>"
                    '<td class="date" dir="ltr">' + e(row["date"]) + "</td>"
                    '<td colspan="6">' + e(UI["noData"]) + "</td></tr>"
                )
                continue
            pct = 0 if peak <= 0 else round(100 * activity(row) / peak)
            bar = '<span class="bar" aria-hidden="true"><span style="width:' + str(pct) + '%"></span></span>' if pct else ""
            body_rows.append(
                "<tr><td><div class=\"day-name\">" + e(row["name"]) + "</div>" + bar + "</td>"
                '<td class="date" dir="ltr">' + e(row["date"]) + "</td>"
                + num_cell(row["docs"]) + num_cell(row["doc_notes"])
                + num_cell(row["apis"]) + num_cell(row["api_notes"])
                + num_cell(row["created"]) + num_cell(row["checked"])
                + "</tr>"
            )
        headers = "".join(
            "<th>" + e(label) + "</th>"
            for label in (
                UI["colDay"], UI["colDate"], labels["documents"], UI["colDocNotes"],
                labels["endpoints"], UI["colApiNotes"], UI["colCreated"], UI["colChecked"],
            )
        )
        body = (
            '<div class="table-wrap"><table><thead><tr>' + headers + "</tr></thead><tbody>"
            + "".join(body_rows) + "</tbody></table></div>"
        )
    return (
        '<section class="block" id="days"><h2>' + e(model["per_day_title"]) + "</h2>"
        + body + "</section>"
    )


def method_badge(method):
    if not method:
        return ""
    key = method.upper()
    css = key.lower() if key in {"GET", "POST", "PUT", "PATCH", "DELETE"} else "other"
    return '<span class="verb ' + css + '" dir="ltr">' + e(method) + "</span>"


def state_pill(state, label):
    tone = "open" if state == "opened" else "closed" if state == "closed" else "unknown"
    return '<span class="pill ' + tone + '">' + e(label) + "</span>"


def wrap_table(headers, body_rows):
    return (
        '<div class="table-wrap" data-filter-wrap><table data-filter><thead><tr>'
        + headers + "</tr></thead><tbody>" + "".join(body_rows) + "</tbody></table>"
        '<p class="filter-empty" data-filter-empty hidden>' + e(UI["filterEmpty"]) + "</p></div>"
    )


def render_table(section, labels):
    kind = section["kind"]
    if kind == "docs":
        headers = "<th>" + e(UI["colTitle"]) + "</th><th>" + e(UI["colCategory"]) + "</th><th>" + e(labels["comments"]) + "</th>"
        rows = [
            "<tr><td>" + e(row["title"]) + "</td><td>" + e(row["category"]) + "</td>"
            '<td class="num">' + str(int(row["notes"])) + "</td></tr>"
            for row in section["rows"]
        ]
    elif kind == "apis":
        has_doc = any(row.get("doc_title") for row in section["rows"])
        doc_th = ("<th>" + e(UI["colDocument"]) + "</th>") if has_doc else ""
        headers = (
            "<th>" + e(UI["colName"]) + "</th><th>" + e(UI["colCategory"]) + "</th>" + doc_th + "<th>"
            + e(UI["colEndpoint"]) + "</th><th>" + e(labels["comments"]) + "</th>"
        )
        rows = []
        for row in section["rows"]:
            endpoint = method_badge(row["method"])
            if row["path"]:
                endpoint += '<code dir="ltr">' + e(row["path"]) + "</code>"
            doc_td = ("<td>" + e(row.get("doc_title") or "-") + "</td>") if has_doc else ""
            rows.append(
                "<tr><td>" + e(row["name"]) + "</td><td>" + e(row["category"]) + "</td>" + doc_td
                + "<td class=\"endpoint\">" + endpoint + '</td><td class="num">' + str(int(row["notes"])) + "</td></tr>"
            )
    elif kind == "created":
        headers = "<th>" + e(UI["colIid"]) + "</th><th>" + e(UI["colTitle"]) + "</th>"
        rows = [
            '<tr><td class="iid"><span dir="ltr">#' + str(int(row["iid"])) + "</span></td><td>"
            + e(row["title"]) + "</td></tr>"
            for row in section["rows"]
        ]
    else:
        headers = "<th>" + e(UI["colIid"]) + "</th><th>" + e(UI["colTitle"]) + "</th><th>" + e(labels["state"]) + "</th>"
        rows = [
            '<tr><td class="iid"><span dir="ltr">#' + str(int(row["iid"])) + "</span></td><td>"
            + e(row["title"]) + "</td><td>" + state_pill(row["state"], row["state_label"]) + "</td></tr>"
            for row in section["rows"]
        ]
    return wrap_table(headers, rows)


def render_sections(model):
    chunks = []
    for section in model["sections"]:
        if section["rows"]:
            content = ""
            if section["total"]:
                content += '<p class="total">' + e(section["total"]) + "</p>"
            content += render_table(section, model["labels"])
        else:
            content = '<p class="empty">' + e(model["empty_label"]) + "</p>"
        chunks.append(
            '<section class="block" id="' + e(section["id"]) + '"><h2><span class="mark tone-'
            + e(section["tone"]) + '"></span>' + e(section["title"]) + "</h2>" + content + "</section>"
        )
    return "".join(chunks)


def render_page(model):
    has_rows = any(section["rows"] for section in model["sections"])
    search = ""
    if has_rows:
        search = (
            '<div class="search"><label for="q">' + e(UI["searchLabel"]) + "</label>"
            '<input id="q" data-search type="search" placeholder="' + e(UI["searchPlaceholder"])
            + '" autocomplete="off"></div>'
        )
    body = (
        render_header(model)
        + render_nav(model)
        + render_summary(model)
        + render_per_day(model)
        + search
        + render_sections(model)
        + '<p class="source">' + e(model["source"]) + "</p>"
    )
    return shell(model["doc_title"], body, with_script=True)


def describe_report(path):
    name = path.name
    if not name.startswith("report-") or not name.endswith(".html"):
        return None
    stem = name[len("report-"):-len(".html")]
    if stem.startswith("week-"):
        kind, rest, kind_label = "week", stem[len("week-"):], UI["kindWeek"]
    elif stem.startswith("month-"):
        kind, rest, kind_label = "month", stem[len("month-"):], UI["kindMonth"]
    elif stem.startswith("range-"):
        kind, rest, kind_label = "range", stem[len("range-"):], UI["kindRange"]
    else:
        kind, rest, kind_label = "day", stem, UI["kindDay"]
    if "_" in rest:
        start, end = rest.split("_", 1)
        label = start + " — " + end
        sort_key = end
    else:
        label = rest
        sort_key = rest
    return {"href": name, "kind": kind, "kind_label": kind_label, "label": label, "sort": sort_key}


def render_index(entries):
    if not entries:
        listing = '<p class="empty">' + e(UI["indexEmpty"]) + "</p>"
    else:
        cards = []
        for entry in entries:
            cards.append(
                '<a class="entry" href="' + e(entry["href"]) + '">'
                '<span class="kind tone-' + e(entry["kind"]) + '">' + e(entry["kind_label"]) + "</span>"
                '<span class="entry-label" dir="ltr">' + e(entry["label"]) + "</span></a>"
            )
        listing = '<div class="entries">' + "".join(cards) + "</div>"
    body = (
        '<header class="mast"><p class="kicker">' + e(UI["kicker"]) + "</p>"
        "<h1>" + e(UI["indexTitle"]) + "</h1>"
        '<p class="meta-line">' + e(UI["indexLead"]) + "</p></header>"
        + listing
    )
    return shell(UI["indexTitle"], body, with_script=False)


def write_index(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    entries = []
    for path in directory.glob("report-*.html"):
        item = describe_report(path)
        if item:
            entries.append(item)
    entries.sort(key=lambda item: (item["sort"], item["href"]), reverse=True)
    dest = directory / "index.html"
    dest.write_text(render_index(entries), encoding="utf-8")
    return dest


def find_edge():
    candidates = [
        shutil.which("msedge"),
        shutil.which("msedge.exe"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for path in candidates:
        if path and Path(path).is_file():
            return str(path)
    return None


def write_pdf(html_path):
    html_path = Path(html_path)
    pdf_path = html_path.with_suffix(".pdf")
    edge = find_edge()
    if not edge:
        return None
    profile = tempfile.mkdtemp(prefix="report-pdf-")
    cmd = [
        edge,
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-pdf-header-footer",
        "--user-data-dir=" + profile,
        "--print-to-pdf=" + str(pdf_path.resolve()),
        html_path.resolve().as_uri(),
    ]
    try:
        subprocess.run(cmd, timeout=45, check=False, capture_output=True)
    except (OSError, subprocess.TimeoutExpired):
        return None
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    if pdf_path.is_file() and pdf_path.stat().st_size > 1000:
        print("[pdf] " + str(pdf_path))
        try:
            from send_report import deliver
            deliver(pdf_path, via="telegram")
        except Exception:
            print("[warn] report was not sent")
        return pdf_path
    return None


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--config")
    args = parser.parse_args(argv)
    cfg = json.loads(Path(args.config or default_config()).read_text(encoding="utf-8"))
    payload = json.loads(Path(args.json).read_text(encoding="utf-8"))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_page(model_for_day(payload, cfg)), encoding="utf-8")
    write_index(out.parent)
    write_pdf(out)
    print("[page] " + str(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
