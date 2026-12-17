# 💳 UPI & Bank Statement Expense Auditor Agent

An interactive financial auditing application that analyzes UPI and bank statement CSV files, categorizes expenses, identifies potentially repeated transaction patterns, and calculates monthly cash flow.

Built using **Python, Streamlit, Pandas, LangGraph, Model Context Protocol (MCP), FastMCP, and Langfuse**.

## 🚀 Project Overview

Managing personal finances through bank statements can be time-consuming. Manually reviewing hundreds or thousands of transactions makes it difficult to understand spending patterns, track monthly expenses, and identify repeated transactions.

The UPI & Bank Statement Expense Auditor simplifies this process through an interactive dashboard and a tool-based financial audit workflow.

Users can upload a CSV statement, review standardized transactions, explore spending insights, and generate a structured financial audit report.

The application combines financial data processing, MCP-based tool integration, workflow orchestration, automated evaluation, and observability.

## ✨ Key Features

- **CSV Upload:** Upload bank and UPI transaction statements.
- **Automatic Column Detection:** Detect common statement columns and map them into a standard format.
- **Transaction Standardization:** Convert different bank statement formats into a consistent transaction structure.
- **Expense Categorization:** Categorize spending using merchant and description keywords.
- **Financial Overview:** Calculate total expenses, income, and net cash flow.
- **Repeated Transaction Detection:** Identify exact-detail matches and possible date/amount matches for manual review.
- **Monthly Financial Analysis:** Calculate monthly expenses, income, and net cash flow.
- **Interactive Dashboard:** Explore financial information through charts, metrics, and transaction tables.
- **AI Audit Report:** Generate a structured financial audit report using a LangGraph-orchestrated MCP workflow.
- **MCP Integration:** Connect the workflow to the official Filesystem MCP server and a custom FastMCP financial server.
- **Langfuse Observability:** Track workflow execution, MCP tool calls, arguments, results, and execution details.
- **Automated Evaluation:** Validate financial calculations and duplicate detection using predefined test cases.
- **Scalability Testing:** Test financial auditing with synthetic datasets containing up to 5,000 transactions.
- **Data Export:** Download standardized transactions, filtered transactions, pattern-review results, and audit reports.

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | Interactive dashboard |
| Pandas | Data processing and financial calculations |
| Plotly | Interactive charts and visualizations |
| LangGraph | Audit workflow orchestration |
| LangChain MCP Adapters | Connecting the workflow to MCP tools |
| MCP / FastMCP | Exposing and integrating financial analysis tools |
| Filesystem MCP | Reading uploaded CSV files |
| Langfuse | Workflow observability and tracing |
| NumPy | Numerical computing |
| Python-dotenv | Environment configuration |
| Ollama | Local LLM configuration |

## 🏗️ System Architecture

The application follows a modular architecture that separates data preprocessing, financial calculations, tool integration, workflow orchestration, and visualization.

### Workflow

1. **Data Upload:** The user uploads a bank or UPI CSV statement through the Streamlit interface.
2. **Column Detection:** The preprocessing module detects available columns and maps them to standard transaction fields.
3. **Transaction Standardization:** Different bank statement formats are converted into a consistent transaction structure.
4. **Filesystem MCP:** The official Filesystem MCP server reads the CSV file and verifies file access.
5. **Financial Analysis:** Pandas-based functions process transaction data and calculate expenses, income, category totals, and monthly cash flow.
6. **MCP Tool Layer:** A custom FastMCP server exposes three financial analysis tools.
7. **LangGraph Orchestration:** LangGraph coordinates the workflow and executes the three financial MCP tools concurrently.
8. **Report Generation:** The workflow combines the tool results into a structured financial audit report.
9. **Dashboard:** Streamlit displays financial summaries, charts, transaction records, and repeated transaction patterns.
10. **Observability:** Langfuse captures workflow traces and MCP tool execution details.

### MCP Integration

The project integrates two MCP servers.

**1. Official Filesystem MCP Server**

- Uses the official `@modelcontextprotocol/server-filesystem` package.
- Provides filesystem access through MCP tools.
- Reads the uploaded CSV file from the project directory.
- Raw CSV contents are not added to Langfuse traces.

**2. Custom FastMCP Financial Server**

A custom FastMCP server exposes three financial analysis tools:

| Tool | Responsibility |
|---|---|
| `analyze_expenses` | Calculate transaction count, total expenses, income, and category totals |
| `detect_duplicates` | Identify potentially repeated transaction patterns |
| `calculate_monthly_burn` | Calculate monthly expenses, income, and net cash flow |

### LangGraph Orchestration

LangGraph manages the execution of the financial auditing workflow.

The current implementation uses deterministic tool orchestration. After the MCP servers are connected, the workflow executes the three financial tools concurrently and collects their results.

Pandas-based functions perform the actual financial calculations.

### Langfuse Observability

Langfuse is integrated to monitor and inspect the workflow execution.

It helps capture:

- Workflow execution traces.
- MCP tool calls.
- Tool arguments and execution results.
- Execution details and timing.
- Trace metadata and session information.

Raw CSV contents are deliberately excluded from the Langfuse traces.

## 📂 Project Structure

```text
upi-expense-auditor-agent/
│
├── data/
│   ├── sample_transactions.csv
│   ├── sample_queries.json
│   └── test_datasets/
│       ├── transactions_100.csv
│       ├── transactions_100_expected.json
│       ├── transactions_100_standardized.csv
│       └── transactions_5000.csv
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

### Prerequisites

Make sure the following are installed:

- Python 3.11
- Node.js and npm
- Git
- Ollama, if using the configured local LLM environment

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

### 5. Configure environment variables

Create a local `.env` file using `.env.example` as a reference.

```env
LANGFUSE_PUBLIC_KEY=your_public_key
LANGFUSE_SECRET_KEY=your_secret_key
LANGFUSE_HOST=https://cloud.langfuse.com
```

Replace the placeholder values with your own Langfuse credentials.

Keep `.env` private. Never commit API keys or credentials to GitHub.

### 6. Filesystem MCP

The project launches the official Filesystem MCP server through `npx`.

Make sure Node.js and npm are installed and available in your system PATH.

The application starts the required MCP subprocess as part of its workflow.

## ▶️ Run the Application

Start the Streamlit dashboard from the project root:

```bash
python -m streamlit run src/app.py
```

Open the local URL displayed in your terminal.

Upload a CSV statement through the sidebar to begin the analysis.

## 🧪 Automated Evaluation

The project includes an automated evaluation suite in the `eval/` directory.

The evaluation suite contains three test cases:

1. Basic financial audit.
2. Duplicate transaction detection.
3. Zero-income and multiple-month calculations.

### Evaluation Results

Previously completed evaluation:

| Metric | Result |
|---|---:|
| Test Cases | 3 |
| Assertions Passed | 24 |
| Total Assertions | 24 |
| Pass Rate | 100% |

Run the evaluation using:

```bash
python eval/run_eval.py
```

The 100% result applies to the implemented test cases and does not guarantee correctness for every possible bank statement.

## 📊 Scalability Testing

The application was additionally tested using synthetic transaction datasets of different sizes.

### Observed Execution Results

| Dataset | Transactions | Execution Time |
|---|---:|---:|
| Small sample | 15 | 8.08 seconds |
| Test dataset 1 | 100 | 8.47 seconds |
| Test dataset 2 | 5,000 | 5.67 seconds |

These are individual observed execution times, not controlled performance benchmarks.

### Verified 5,000-Transaction Audit

The application successfully processed a synthetic dataset containing 5,000 transactions.

| Metric | Verified Result |
|---|---:|
| Total Transactions | 5,000 |
| Debit Transactions | 4,220 |
| Credit Transactions | 780 |
| Total Expenses | ₹52,96,600.00 |
| Total Income | ₹1,16,28,580.00 |
| Net Cash Flow | ₹63,31,980.00 |
| Execution Time | 5.67 seconds |

The total expenses, income, and net cash flow were independently calculated from the original synthetic CSV using Pandas and matched the agent's financial report.

The duplicate detection workflow also executed successfully and flagged repeated transaction patterns for manual review. These flags are not confirmed fraudulent transactions.

## 🔐 Data Privacy

- Use synthetic data for public demonstrations and testing.
- Do not commit personal bank statements or sensitive financial information.
- Keep API keys and credentials in a local `.env` file.
- Never publish actual secret keys in `.env.example` or GitHub.
- Raw CSV contents are not added to Langfuse traces.
- Review transaction matches manually; they are not proof of fraud.

## ⚠️ Current Limitations

- Expense categories are assigned using keyword-based rules.
- Unrecognized descriptions are categorized as `Other`.
- Duplicate detection identifies matching transaction patterns, not confirmed fraudulent payments.
- Accuracy depends on the quality and structure of the uploaded CSV.
- Different bank statement formats may require column mapping or preprocessing adjustments.
- Execution timings can vary depending on hardware, system load, and process startup overhead.
- The current workflow uses deterministic tool orchestration rather than autonomous LLM-based tool selection.

## 🔮 Future Improvements

- Custom expense categories and user-defined rules.
- Budget planning and spending alerts.
- More advanced transaction anomaly detection.
- Improved duplicate detection using additional transaction context.
- Expanded evaluation with larger and more diverse datasets.
- Controlled performance benchmarking across different dataset sizes.
- Enhanced financial insights and reporting.
- Secure deployment for multi-user access.

## 👨‍💻 Author

**Umang Singhal**

B.Tech – Computer Science Engineering (Artificial Intelligence & Machine Learning)

GitHub: https://github.com/US392004

---

⭐ If you find this project useful, consider giving the repository a star.
