# 🪙 BullionBrief

**Your morning news digest for Indian jewellery stocks.**

BullionBrief pulls the last 24 hours of news on **PC Jeweller**, **Kalyan Jewellers** and **Malabar Gold & Diamonds** from Google News. It sorts every story into **Financial**, **Products** or **General** and saves a clean HTML and PDF report. You can schedule it to run every morning.

## Features

- 📰 **No scraping, no browser.** Reads Google News RSS directly, so there's no Selenium, chromedriver or CAPTCHAs.
- 🗂️ **Auto-categorised.** Keyword matching sorts headlines into:
  - **Financial:** shares, results, profit, NSE/BSE filings, ratings
  - **Products:** launches, collections, showroom openings, campaigns
  - **General:** everything else
- 📊 **Summary table.** Article counts per company and category.
- 🔗 **Clickable headlines.** Each one shows the real publisher and the time it was published.
- 🧹 **Clean output.** Duplicates removed, Unicode (₹, –) handled properly.
- ⏰ **Runs every morning** via Windows Task Scheduler.

## Installation

```bash
git clone https://github.com/<your-username>/BullionBrief.git
cd BullionBrief
pip install -r requirements.txt
```

## Usage

```bash
python news_report.py
```

Reports are saved to:

```
~/Downloads/NewsReports/News_Report_YYYY-MM-DD.html
~/Downloads/NewsReports/News_Report_YYYY-MM-DD.pdf
```

## Configuration

Edit the settings at the top of `news_report.py`:

| Setting | What it does |
|---|---|
| `COMPANIES` | Companies to track. The format is `display name: search query`. |
| `SITES` | Restrict results to certain sites, e.g. `["moneycontrol.com", "economictimes.indiatimes.com"]`. Leave it empty for all sources. |
| `HOURS_BACK` | How far back to look (default `24`). |
| `CATEGORY_KEYWORDS` | Keywords that decide the Financial and Products categories. |
| `OUTPUT_DIR` | Where the reports are saved. |
| `OPEN_WHEN_DONE` | Opens the HTML report automatically after a manual run (Windows). |

## Run it every morning (Windows)

Find your Python path:

```cmd
where python
```

Create a daily task for 8:00 AM:

```cmd
schtasks /create /tn "BullionBrief" /sc daily /st 08:00 /tr "\"C:\Path\To\python.exe\" \"C:\Path\To\BullionBrief\news_report.py\""
```

> 💡 If your PC is often off at 8 AM, open **Task Scheduler**, find **BullionBrief** and tick **Settings → "Run task as soon as possible after a scheduled start is missed"**.

On macOS or Linux, use cron instead:

```bash
0 8 * * * /usr/bin/python3 /path/to/BullionBrief/news_report.py
```

## Sample output

```
Jewellery Stocks - Daily News Report
Last 24 hours | 5 articles

Company                   Financial  Products  General  Total
PC Jeweller                   1          0        1       2
Kalyan Jewellers              1          1        0       2
Malabar Gold & Diamonds       0          1        0       1

Financial News (2)
  Kalyan Jewellers
   1. Kalyan Jewellers shares jump 6% after Q2 profit rises 40%
      Moneycontrol | 27 Nov 2026, 02:01 PM
...
```

## Project structure

```
BullionBrief/
├── news_report.py
├── requirements.txt
└── README.md
```

## Disclaimer

This tool is for informational purposes only and is not financial advice. News comes from Google News and belongs to its original publishers.
