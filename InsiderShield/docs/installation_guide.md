# Installation and Execution Guide (Windows)

## Before you start
You need **Python 3.10 or newer** installed. Check by opening Command Prompt and typing `python --version`.
If Python is missing, download it from https://www.python.org/downloads/ and **tick "Add Python to PATH"** during installation.

## Step 1 - Extract the ZIP
Right-click `InsiderShield.zip` -> **Extract All...** -> choose a folder, e.g. `C:\Projects`.
You will get a folder named `InsiderShield`.

## Step 2 - Open the folder in VS Code
Open VS Code -> **File -> Open Folder...** -> select the `InsiderShield` folder (the one that contains `app.py`).

## Step 3 - Open the VS Code terminal
Menu **Terminal -> New Terminal** (shortcut: Ctrl + `). Make sure the path shown ends with `InsiderShield`.

## Step 4 - Install the dependencies
```
pip install -r requirements.txt
```
If `pip` is not recognised, use: `python -m pip install -r requirements.txt`

## Step 5 - Run the application
```
streamlit run app.py
```
Your browser opens `http://localhost:8501`. (If it does not, copy that address into the browser.)
To stop the app press **Ctrl + C** in the terminal.

## Step 6 - Use the sample data
The dashboard loads the synthetic sample dataset automatically. Explore the six pages from the left sidebar.

## Step 7 - Upload a CSV file
1. Open **Data Upload** in the sidebar.
2. Click **Browse files** and choose a CSV (try `data/test_files/upload_test_small.csv`).
3. Check the preview and the validation message. Warnings show what was fixed automatically; errors mean the file cannot be used.

## Step 8 - Analyse employee activities
Click **Analyse Activities**. All pages now show the uploaded file's results.
Click **Reset to Sample Dataset** (sidebar or Data Upload page) to return to the sample data.

## Step 9 - Download reports
Open **Reports**, choose a report tab and click its **Download ... (CSV)** button.
**Save all reports to the reports/ folder** writes all four reports into the project's `reports` folder.

## Running the tests
```
python -m unittest discover -s tests -v
```

## Common problems
| Problem | Fix |
|---|---|
| `'streamlit' is not recognized` | Use `python -m streamlit run app.py` |
| `pip` not found | Use `python -m pip install -r requirements.txt` |
| Port already in use | `streamlit run app.py --server.port 8502` |
| Browser shows old data | Press **R** in the page or reload the browser tab |

## If `pip install` fails while "building pandas" (Meson / vswhere.exe / Visual Studio error)
Your Python is probably too new for some packages to have ready-made Windows files (this happened with Python 3.15).
Install **Python 3.12** from python.org (tick "Add python.exe to PATH"), open a NEW Command Prompt in the project folder and run:
```
py -3.12 -m pip install -r requirements.txt
py -3.12 -m streamlit run app.py
```
