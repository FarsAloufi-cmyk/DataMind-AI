# DataMind AI

### Turn Data into Decisions.

DataMind AI is an AI-powered business intelligence and data
analytics platform that transforms raw business data into
actionable insights, interactive dashboards, and executive reports.

The platform combines Python-based data processing with
large language models to help users analyze business performance
and make data-driven decisions.

## Live Demo

https://datamind-ai-faris.streamlit.app

## Project Overview

Businesses often store valuable information in Excel and CSV
files but lack efficient tools to analyze and interpret their data.

DataMind AI addresses this challenge by providing an integrated
platform for data preparation, business analytics, interactive
visualization, and natural language data analysis.

## Key Features

### Data Upload
- Upload CSV and Excel files.
- Automatic CSV encoding and delimiter detection.
- Flexible column mapping.
- Interactive data preview.

### Data Cleaning and Quality
- Missing value detection.
- Duplicate record detection.
- Optional duplicate removal.
- Data type validation.
- Invalid value detection.
- Date and numeric format handling.

### Business Analytics
- Descriptive analytics.
- Sales and profitability analysis.
- Trend analysis.
- Regional performance analysis.
- Product performance analysis.
- Interactive data filtering.

### Key Performance Indicators

| KPI | Definition |
| --- | --- |
| Total Revenue | Sum of sales values |
| Total Profit | Sum of profit values |
| Total Orders | Number of distinct order IDs |
| Total Customers | Number of distinct customer IDs |
| Average Order Value | Revenue divided by distinct orders |
| Profit Margin | Total profit divided by revenue, multiplied by 100 |

### Interactive Data Visualization
- Monthly sales trends.
- Sales by category.
- Profit by region.
- Top-performing products.
- Sales distribution.
- Sales and profit relationships.

### AI Assistant
- Supports English and Arabic questions.
- Uses Groq API for natural language understanding.
- Converts supported questions into structured analysis operations.
- Performs calculations using Python and Pandas.
- Returns data-driven results instead of AI-generated numbers.
- Respects the selected dashboard filters.
- Handles unsupported questions gracefully.

### Business Insights
- Identifies business opportunities.
- Highlights performance issues.
- Analyzes sales and profitability patterns.
- Provides recommendations supported by numerical evidence.

### Executive Reports
- Business performance summaries.
- Key performance indicators.
- Data-driven findings and recommendations.
- Printable reports that can be saved as PDF.

## Technology Stack

| Technology | Purpose |
| --- | --- |
| Python | Core application development |
| Pandas | Data processing and analytics |
| NumPy | Numerical operations |
| Streamlit | Web application interface |
| Plotly | Interactive data visualization |
| Groq API | Natural language understanding |
| OpenPyXL | Excel file processing |
| Python-dotenv | Environment variable management |
| Git | Version control |
| GitHub | Source code management |
| Streamlit Community Cloud | Cloud deployment |

## System Architecture

```mermaid
flowchart TD
    A[User] --> B[Streamlit Interface]
    B --> C[CSV or Excel Upload]
    C --> D[Data Cleaning and Validation]
    D --> E[Python Analytics Engine]
    E --> F[KPI Dashboard]
    E --> G[Plotly Visualizations]
    E --> H[Business Insights]
    B --> I[Natural Language Question]
    I --> J[Groq LLM API]
    J --> K[Validated Analysis Plan]
    K --> E
    E --> L[Verified AI Assistant Results]
    E --> M[Executive Reports]
```

## AI Workflow

DataMind AI separates natural language understanding from
numerical calculations.

1. The user submits a business question.
2. The language model interprets the question.
3. The application validates the requested analysis.
4. Python executes the supported analytical operation.
5. The application displays the calculated results.

The language model is not responsible for generating
or performing the numerical calculations.

## Example AI Questions

- What is the total revenue?
- What is the profit margin?
- Which region has the highest profit?
- Show the top 5 products by sales.
- Show the monthly sales trend in 2017.
- What is the total number of customers?

The assistant also supports equivalent questions in Arabic.

## Dataset

The project was developed and tested using the Sample
Superstore dataset, containing:

- 9,994 records.
- 21 columns.
- Sales and profit information.
- Customer and product information.
- Geographic and time-based business data.

The original Sample Superstore dataset is not included. When it is absent, the application opens with 240 deterministic, explicitly labeled synthetic retail records so visitors can explore the dashboard without uploading a file. The sample analysis results below refer only to the previously tested Superstore dataset, not the built-in demo. Users can upload compatible CSV or Excel data.

## Sample Analysis Results

Results obtained using the Sample Superstore dataset:

| Business Metric | Result |
| --- | ---: |
| Total Revenue | $2,297,200.86 |
| Total Profit | $286,397.02 |
| Total Orders | 5,009 |
| Total Customers | 793 |
| Average Order Value | $458.61 |
| Profit Margin | 12.47% |

These results represent the full sample dataset
without dashboard filters.

## Project Structure

```text
DataMind-AI/
│
├── app/
│   └── app.py
│
├── src/
│   ├── __init__.py
│   ├── data_loader.py
│   ├── data_cleaning.py
│   └── ai_assistant.py
│
├── tests/
│   └── check_ai_connection.py
│
├── .gitignore
├── requirements.txt
└── README.md
```

The supported Streamlit entry point is `app/app.py`. The `src/` directory contains earlier standalone utilities; the current dashboards and AI planner are implemented in the entry point.

## Installation and Local Setup

### 1. Clone the Repository

```bash
git clone https://github.com/FarsAloufi-cmyk/DataMind-AI.git
cd DataMind-AI
```

The repository is public.

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

### 3. Install Dependencies

On Windows:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

On macOS/Linux:

```bash
.venv/bin/python -m pip install -r requirements.txt
```

### 4. Configure the API Key (optional for dashboards)

Create a local `.env` file in the project root:

```env
GROQ_API_KEY=your_api_key_here
```

Never commit or share your actual API key. An API key is needed only for the natural-language AI assistant, not the dashboards or reports.

### 5. Run the Application

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/app.py
```

On macOS/Linux:

```bash
.venv/bin/python -m streamlit run app/app.py
```

### 6. Verify the AI Connection (optional)

```powershell
.\.venv\Scripts\python.exe tests/check_ai_connection.py
```

## Security and Privacy

- API credentials are stored outside the source code.
- Environment files are excluded from version control.
- AI requests use questions and field information rather
  than sending complete dataset rows to the language model.
- Analytical operations are validated before execution.
- Numerical results are calculated using Python.
- Local datasets are excluded from the repository.

The hosted Streamlit app processes uploaded files on its server, not exclusively on the user's device. Use non-sensitive or synthetic records in the public demo. AI requests can include question text and field names; never place private information in those questions. For sensitive work, run locally and review your provider's privacy terms.

## Testing

Run the offline regression tests after installing requirements:

```bash
python -m unittest discover -s tests -p 'test_*.py'
```


The following functionality has been manually tested:

- CSV and Excel file uploads.
- Data cleaning and validation.
- KPI calculations.
- Dashboard filters.
- Interactive visualizations.
- English and Arabic AI questions.
- Consistency between AI results and dashboard metrics.
- Unsupported question handling.
- Report generation and saving as PDF.
- Cloud deployment.

## Limitations

- Designed primarily for structured business datasets.
- KPI availability depends on the available dataset columns.
- AI analysis is limited to supported analytical operations.
- API availability and usage are subject to provider limits.
- PDF reports are saved through the browser print functionality.
- Advanced forecasting and database integration are not
  implemented in the current version.

## Future Improvements

- SQL and database integration.
- Predictive analytics and sales forecasting.
- Expanded automated testing.
- Custom dashboard generation.
- Improved AI analysis capabilities.
- Enhanced report automation.

## Project Status

Version: V3

Status: Functional MVP — deployed previously and manually tested; the current demo fallback and regression tests support reproducibility.

## Author

Faris Aloufi

Information Systems Student

Interests:
- Artificial Intelligence
- Data Analytics
- Business Intelligence
- Information Systems

GitHub:
https://github.com/FarsAloufi-cmyk

---

**DataMind AI | Turn Data into Decisions.**
