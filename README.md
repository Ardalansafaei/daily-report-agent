# ایجنت گزارش روزانه

گزارش روزانه‌ی فعالیت QA من در مخزن `accommodation-qa`: اسناد بررسی‌شده، APIهای تست‌شده، ایشوهای ثبت‌شده و ایشوهای بررسی‌شده با وضعیتشان.

## فایل‌ها

| مسیر | کار |
|---|---|
| `AGENTS.md` | دستورهای ایجنت؛ از همین‌جا شروع می‌شود. |
| `docs/report-guide.md` | تعریف هر بخش، قاعده‌ی شمارش و محدودیت‌ها. |
| `config/report-config.json` | برچسب‌های فارسی و نشانه‌های تشخیص نوع کامنت. |
| `tools/daily-report.ps1` | جمع‌آوری گزارش روز و ذخیره‌ی آن در پایگاه محلی (فقط خواندن از گیت‌لب). |
| `tools/report_store.py` | نگهداری روزها و ساخت گزارش هفتگی یا ماهانه از پایگاه محلی. |
| `tools/report_page.py` | ساخت صفحهٔ وب گزارش از همان عددها. |
| `tools/send_report.py` | فرستادن PDF به تلگرام، المنت یا ایمیل، اگر در `.env` روشن شده باشد. |
| `tools/report_server.py` | نمایش صفحه‌ها و دکمهٔ ارسال به تلگرام روی `127.0.0.1:8790`. |

## استفاده

از این پوشه اجرا کن:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools\daily-report.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File tools\daily-report.ps1 -Date 1405/08/12
powershell -NoProfile -ExecutionPolicy Bypass -File tools\daily-report.ps1 -Date 2026-10-20 -From 09:00 -To 18:00
```

صفحهٔ گزارش در `.tmp/daily-report/report-<date>.html` ساخته می‌شود و مسیرش روی ترمینال با `[page]` چاپ می‌شود. فایل متنی و PDF کنار همان صفحه هم می‌مانند. همان روز در `.data/reports.db` ذخیره می‌شود تا گزارش هفتگی و ماهانه بدون خواندن دوبارهٔ گیت‌لب ساخته شود.

بات مشترک تلگرام در `config/telegram.json` است و گزارش هر کسی به همان بات می‌رود. نام فایل ارسالی نام کاربر، نوع گزارش و تاریخ است. برای المنت یا ایمیل، در `.env` مقدار `REPORT_SEND` را پر کن. ارسال دستی:

```powershell
python tools\send_report.py --pdf .tmp\daily-report\report-2026-11-30.pdf --via telegram
```

## نکته‌های امنیتی

- فقط `GET`؛ هیچ کامنت، ایشو یا صفحه‌ای ساخته یا ویرایش نمی‌شود.
- همه‌ی تماس‌های گیت‌لب از راه `tools/gitlab.ps1` انجام می‌شود؛ `.env` خوانده یا چاپ نمی‌شود.
- هیچ فایلی از ایجنت اصلی QA و تسک‌هایش تغییر نمی‌کند.
