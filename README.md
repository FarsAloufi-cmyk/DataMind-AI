# DataMind AI

**Turn Data into Decisions.** Explore sales and profit from a CSV or Excel file,
ask questions in English or Arabic, and download a report for the current selection.

حلّل المبيعات والأرباح من ملفك، واسأل بالعربية أو الإنجليزية، ثم نزّل تقريرًا حسب الفلاتر المختارة.

[Live app](https://datamind-ai-faris.streamlit.app) · [Example sales file](examples/demo_sales.csv)

## Try it in a minute

The app opens with 12 fictional sales lines from January through June 2025.
No account or API key is needed to explore the dashboard.

1. In **Overview**, compare $2,000 in revenue with $370 in profit. Two lines
   belong to order 001, so the dashboard counts 11 orders.
2. Select **West** under **Filters → Region**. Revenue changes to $820 and profit to $165.
3. Open **Reports** to download the filtered HTML report. Use your browser's
   print dialog to save it as a PDF.
4. Clear the filter. With the assistant enabled, ask **ما المنطقة الأكثر ربحًا؟**
   or **Which region has the highest profit?** West leads with $165.
   Expand the analysis plan to check how the question was interpreted.

## Use your own data

Upload a CSV or XLSX file in the sidebar. Choose the worksheet or check the CSV
encoding and delimiter. Confirm the date and number formats, then review
**Column Mapping** and **Data Quality** before using the results.

| Business field | Example header | What it enables |
| --- | --- | --- |
| Sales | المبيعات | Total revenue |
| Profit | الربح | Total profit and, with sales, profit margin |
| Order ID | رقم الطلب | Distinct orders and, with sales, average order value |
| Customer ID | رقم العميل | Distinct customers |
| Order Date | تاريخ الطلب | Monthly trends and year filters |
| Region, Category, Product Name | المنطقة، الفئة، اسم المنتج | Filters, breakdowns and rankings |

Each row should represent a sales line. Repeating a full order total on every
line will inflate revenue. Duplicate removal is optional. Changing currency
only changes the displayed label.

Totals use available values. Average order value divides revenue by distinct
orders. Margin divides profit by revenue and multiplies by 100. Ratios with
missing inputs or a zero denominator display **N/A**. The assistant requires
complete inputs for the requested metric.

## How the assistant works

Groq receives the question and mapped field names. It proposes an analysis plan.
Python validates the operation, metric, grouping and filters. Pandas calculates
the answer on the dashboard selection using the same KPI functions as the report.

Supported questions cover one metric at a time, with exact filters, totals,
grouping, rankings or monthly trends. Forecasts and causal explanations are
outside the current scope. Check the plan if a question could have multiple meanings.

Uploaded files are processed on the Streamlit server. Dataset rows are excluded
from the Groq request. Keep private records out of questions and use a trusted
deployment for sensitive data.

## Run locally

Tested with Python 3.12. From a terminal:

```bash
git clone https://github.com/FarsAloufi-cmyk/DataMind-AI.git
cd DataMind-AI
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app/app.py
```

On Windows PowerShell, replace the activation line with
`& .\.venv\Scripts\Activate.ps1`.

For the optional assistant, set `GROQ_API_KEY` in the environment or a local
`.env` file in the project root and restart Streamlit. Keep the key out of Git.

## Code and tests

| File | Responsibility |
| --- | --- |
| [app/app.py](app/app.py) | Streamlit interface, filters, Plotly charts and printable reports |
| [src/data_loader.py](src/data_loader.py) | CSV and Excel input, CSV export |
| [src/data_cleaning.py](src/data_cleaning.py) | Bilingual field matching, parsing and quality checks |
| [src/metrics.py](src/metrics.py) | Shared KPI and grouped calculations |
| [src/ai_assistant.py](src/ai_assistant.py) | Groq request, plan validation and execution |

Run the offline tests with `python -m unittest discover -s tests`.
To send a separate live test request to Groq, run
`python tests/check_ai_connection.py` with your key configured.

## Author

[Faris Aloufi](https://github.com/FarsAloufi-cmyk) · Information Systems Student
Artificial Intelligence · Data Analytics · Business Intelligence
