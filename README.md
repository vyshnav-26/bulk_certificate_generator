# 🎓 Bulk Certificate Generator

A lightweight, high-performance web tool built for hackathons, workshops, and educational programs. Upload a spreadsheet of candidate details (**CSV** or **Excel .xlsx**) and instantly generate beautifully styled, vector-quality **PDF certificates** bundled into a single downloadable **ZIP** archive.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.x-000000?style=flat&logo=flask&logoColor=white)
![ReportLab](https://img.shields.io/badge/ReportLab-4.x-00599C?style=flat)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?style=flat&logo=bootstrap&logoColor=white)

---

## 🚀 Key Features

- **Multi-Format Input:** Accepts both `.csv` and `.xlsx` (Excel) candidate datasets.
- **Pure Vector PDF Generation:** Uses ReportLab directly—no external fonts, heavy image assets, or headless browser overhead. Renders crisp, print-ready A4 landscape certificates.
- **Smart Auto-Shrink Typography:** Dynamically reduces font sizes for long names and course titles to prevent text overflows and maintain aesthetic balance.
- **Embedded Verification QR Code:** Generates a unique tracking identifier (e.g., `CERT-2026-0001`) and renders a scannable QR code directly onto each certificate.
- **Audit Manifest (`index.csv`):** Automatically includes a summary manifest in every generated ZIP file, linking certificate IDs to recipient names, course titles, and PDF filenames.
- **Modern Web Interface:** Clean Bootstrap 5 UI featuring drag-and-drop file uploads, real-time feedback, sample file download, and loading animations.
- **Robust Error Handling:** Validates required columns, sanitizes filenames, handles missing optional fields, trims whitespace, and limits upload size (5 MB / 500 rows).

---

## 📁 Repository Structure

```text
bulk_certificate_generator/
├── app.py              # Flask server, route handling, CSV/Excel parsing, ZIP packaging
├── certificate.py      # PDF layout engine using ReportLab (borders, text, QR code)
├── requirements.txt    # Project dependencies
├── sample_data.csv     # Sample dataset for testing
├── templates/
│   └── index.html      # Drag-and-drop web upload interface
└── README.md           # Documentation
```

---

## 🛠️ Installation & Setup

### 1. Prerequisites
- **Python 3.10+**
- `pip` package manager

### 2. Clone and Navigate
```bash
git clone <repository-url>
cd bulk_certificate_generator
```

### 3. Create and Activate a Virtual Environment
- **Windows (PowerShell):**
  ```powershell
  python -m venv venv
  .\venv\Scripts\Activate.ps1
  ```
- **Windows (Command Prompt):**
  ```cmd
  python -m venv venv
  venv\Scripts\activate.bat
  ```
- **macOS / Linux:**
  ```bash
  python3 -m venv venv
  source venv/bin/activate
  ```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

---

## 💻 Running the Application

Start the local Flask development server:

```bash
python app.py
```

Once started, open your web browser and navigate to:
```text
http://127.0.0.1:5000
```

---

## 📖 How to Use

1. **Prepare Data:** Create a CSV or Excel file containing candidate details, or click **"sample_data.csv"** on the home page to download a pre-formatted template.
2. **Upload:** Drag and drop your `.csv` or `.xlsx` file into the upload zone (or click to browse).
3. **Generate:** Click **"Generate Certificates"**.
4. **Download:** The browser will automatically download `certificates.zip`.
5. **Inspect Output:** Unzip to find individual PDF certificates and the `index.csv` manifest.

---

## 📊 Input Data Format

The uploaded file must contain the following columns (headers are case-insensitive and leading/trailing whitespace is ignored):

| Column | Required | Description | Example |
| :--- | :---: | :--- | :--- |
| `name` | **Yes** | Full name of the candidate / recipient | `Jane Doe` |
| `course` | **Yes** | Title of the course, workshop, or program | `Machine Learning Fundamentals` |
| `date` | **Yes** | Issue or completion date | `15-06-2026` |
| `issuer` | No | Issuing organization or authority *(defaults to `Department of AI & Data Science`)* | `School of Computing` |

### Sample CSV (`sample_data.csv`)
```csv
name,course,date,issuer
Jane Doe,Machine Learning Fundamentals,15-06-2026,Department of AI & Data Science
Rahul Sharma,Deep Learning with TensorFlow and Keras,22-07-2026,Department of AI & Data Science
Dr. Alexandrina Konstantinopoulos-Webb,Data Science and Statistical Analysis for Business Intelligence,30-08-2026,School of Computing
Priya Nair,Python Programming,10-09-2026,
```

---

## 🎨 Certificate Design & Layout Details

Each certificate is drawn programmatically on an **A4 Landscape** canvas (842 × 595 points) using `certificate.py`:

- **Background:** Soft warm cream tone (`#FFF9EC`).
- **Borders:** Double-lined framed border (3 pt navy blue `#1F3A5F` outer border, 1 pt gold `#C9A227` inner border).
- **Typography:**
  - Header: `Times-Bold` ("CERTIFICATE") and `Helvetica` ("OF ACHIEVEMENT").
  - Recipient Name: `Times-Bold` in gold-brown (`#8B6B0F`), auto-scaled to fit within 600 pt width.
  - Course Title: `Times-Bold` in dark blue (`#1F3A5F`), auto-scaled.
- **Footer Elements:**
  - **Date:** Formatted date string at bottom-left.
  - **Signatory:** Signature baseline with issuing authority centered at bottom.
  - **Verification:** Native ReportLab QR code at bottom-right encoding the unique Certificate ID (e.g., `CERT-2026-0001`).

---

## 📦 Output Structure (Inside Downloaded ZIP)

```text
certificates.zip
├── index.csv                                         # Audit manifest
├── Jane_Doe_CERT-2026-0001.pdf                       # Individual certificates
├── Rahul_Sharma_CERT-2026-0002.pdf
└── ...
```

### Manifest Format (`index.csv`)
| cert_id | name | course | date | filename |
| :--- | :--- | :--- | :--- | :--- |
| `CERT-2026-0001` | Jane Doe | Machine Learning Fundamentals | 15-06-2026 | `Jane_Doe_CERT-2026-0001.pdf` |
| `CERT-2026-0002` | Rahul Sharma | Deep Learning with TensorFlow and Keras | 22-07-2026 | `Rahul_Sharma_CERT-2026-0002.pdf` |

---

## ⚙️ Configuration & Limits

You can adjust these settings at the top of `app.py`:

```python
MAX_ROWS = 500                         # Maximum allowed rows per upload
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB upload limit
ID_PREFIX = "CERT-2026-"               # Certificate ID prefix
DEFAULT_ISSUER = "Department of AI & Data Science"  # Fallback issuer
```

---

## ❓ Troubleshooting

| Issue | Cause | Solution |
| :--- | :--- | :--- |
| `ModuleNotFoundError: No module named 'reportlab'` | Missing package in active Python environment | Run `pip install -r requirements.txt` within your virtual environment |
| `Missing columns: name, course, date` | Spreadsheet headers do not match expected names | Check row 1 of your spreadsheet and ensure `name`, `course`, and `date` exist |
| `File contains X rows, which exceeds limit of 500` | Dataset exceeds batch threshold | Split your dataset into files with 500 rows or fewer, or increase `MAX_ROWS` in `app.py` |
| `Request Entity Too Large (413)` | File size exceeds 5 MB | Reduce spreadsheet file size or adjust `MAX_CONTENT_LENGTH` in `app.py` |
| PowerShell script execution error | Execution policy restrictions on Windows | Run `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser` in PowerShell and re-activate venv |

---

## 📄 License

This project was developed for hackathon and educational demonstrations. Feel free to use and adapt it for your events!
