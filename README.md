# 💳 UPI & Bank Statement Expense Auditor Agent

An interactive financial auditing application that analyzes UPI and bank statement CSV files, categorizes expenses, identifies potentially repeated transaction patterns, and calculates monthly cash flow.

Built using **Python, Streamlit, Pandas, LangGraph, and Model Context Protocol (MCP)**.

## 🚀 Project Overview

Managing personal finances through bank statements can be time-consuming. Manually reviewing hundreds of transactions makes it difficult to understand spending patterns, track monthly expenses, and identify repeated transactions.

The UPI & Bank Statement Expense Auditor simplifies this process through an interactive dashboard and a tool-based financial audit workflow.

Users can upload a CSV statement, review standardized transactions, explore spending insights, and generate a structured financial audit report.

## ✨ Key Features

- **CSV Upload:** Upload bank and UPI transaction statements.
- **Automatic Column Detection:** Detect common statement columns and map them into a standard format.
- **Transaction Standardization:** Convert different bank statement formats into a consistent transaction structure.
- **Expense Categorization:** Categorize spending using merchant and description keywords.
- **Financial Overview:** Calculate total expenses, income, and net cash flow.
- **Repeated Transaction Detection:** Identify exact-detail matches and possible date/amount matches for manual review.
- **Monthly Financial Analysis:** Calculate monthly expenses, income, and net cash flow.
- **Interactive Dashboard:** Explore financial information through charts, metrics, and transaction tables.
- **AI Audit Report:** Execute a LangGraph workflow using MCP financial tools and generate a structured report.
- **Data Export:** Download standardized transactions, filtered transactions, pattern-review results, and audit reports.

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | Interactive dashboard |
| Pandas | Data processing and financial calculations |
| Plotly | Interactive charts and visualizations |
| LangGraph | Audit workflow orchestration |
| MCP / FastMCP | Exposing financial analysis functions as tools |
| LangChain MCP Adapters | Connecting the LangGraph workflow to MCP tools |
| NumPy | Numerical computing |
| Python-dotenv | Environment configuration |

## 🏗️ System Architecture

The application follows a modular architecture:

1. **Data Upload:** The user uploads a bank or UPI CSV statement through Streamlit.
2. **Preprocessing:** The application detects columns, standardizes transaction fields, and prepares the data.
3. **Financial Analysis:** Pandas-based functions calculate expenses, income, category totals, and monthly cash flow.
4. **MCP Tool Layer:** A custom MCP server exposes three financial analysis tools.
5. **LangGraph Orchestration:** LangGraph executes the three MCP tools concurrently and collects their results.
6. **Report Generation:** The application converts the verified tool results into a structured financial audit report.
7. **Dashboard:** Streamlit displays financial summaries, charts, transaction records, and repeated patterns.

### MCP Tools

| Tool | Responsibility |
|---|---|
| `analyze_expenses` | Calculate transaction count, expenses, income, and category totals |
| `detect_duplicates` | Identify potentially repeated transaction patterns |
| `calculate_monthly_burn` | Calculate monthly expenses, income, and net cash flow |

The current LangGraph workflow uses deterministic tool orchestration with concurrent MCP execution. Financial calculations are performed by Pandas-based functions.

## 📂 Project Structure

```text
upi-expense-auditor-agent/
│
├── data/
│   ├── sample_transactions.csv
│   └── sample_queries.json
│
├── eval/
│   ├── dataset.json
│   ├── run_eval.py
│   └── failure_case.md
│
├── src/
│   ├── agent/
│   │   ├── graph.py
│   │   ├── mcp_server.py
│   │   └── tools.py
│   │
│   ├── preprocessing/
│   │   ├── csv_processor.py
│   │   └── test_processor.py
│   │
│   ├── app.py
│   ├── config.py
│   └── prompts.py
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/US392004/upi-expense-auditor-agent.git
```

### 2. Navigate to the project directory

```bash
cd upi-expense-auditor-agent
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

## ▶️ Run the Application

Start the Streamlit dashboard from the project root:

```bash
python -m streamlit run src/app.py
```

Open the local URL displayed in your terminal.

Upload a CSV statement through the sidebar to begin the analysis.

## 🧪 Evaluation

The project includes an automated evaluation suite in `eval/`.

The initial evaluation suite contains three test cases:

- Basic financial audit
- Duplicate transaction detection
- Zero-income and multiple-month calculations

**Previously reported evaluation result:**

| Metric | Result |
|---|---:|
| Test cases | 3 |
| Assertions passed | 24 |
| Total assertions | 24 |
| Pass rate | 100% |

Run the evaluation using:

```bash
python eval/run_eval.py
```

The 100% result applies to the included test cases and does not guarantee correctness for every possible bank statement.

## 🔐 Data Privacy

- Use synthetic data for public demonstrations.
- Do not commit personal bank statements or sensitive financial information.
- Keep API keys and credentials in a local `.env` file.
- Never publish actual secret keys in `.env.example` or GitHub.
- Review transaction matches manually; they are not proof of fraud.

## ⚠️ Current Limitations

- Expense categories are assigned using keyword-based rules.
- Unrecognized descriptions are categorized as `Other`.
- Duplicate detection identifies matching transaction patterns, not confirmed fraudulent payments.
- Accuracy depends on the quality and structure of the uploaded CSV.
- Different bank statement formats may require column mapping or preprocessing adjustments.

## 🔮 Future Improvements

- Custom expense categories and user-defined rules.
- Budget planning and spending alerts.
- More advanced transaction anomaly detection.
- Improved duplicate detection using additional transaction context.
- Expanded evaluation with larger and more diverse datasets.
- Verified Langfuse observability and tracing integration.
- Deployment for secure multi-user access.

## 👨‍💻 Author

**Umang Singhal**

B.Tech – Computer Science Engineering (Artificial Intelligence & Machine Learning)

GitHub: https://github.com/US392004

---

⭐ If you find this project useful, consider giving the repository a star.