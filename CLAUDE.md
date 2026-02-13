# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Overview

Whistler is a stock monitoring application (股票监控) built with Python. It supports real-time quotes for Shanghai A-shares, Hong Kong stocks, and US stocks.

## Technology Stack

- **GUI Framework**: Tkinter (primary) / PySide6 (alternative)
- **Data Sources**: AKShare (A-shares), yfinance (US/HK stocks)
- **Packaging**: PyInstaller

## Repository Structure

```
Whistler/
├── main_tkinter.py      # Tkinter version (recommended, built-in GUI)
├── main.py               # PySide6 version
├── run.bat               # Windows launch script
├── build.py              # PyInstaller packaging script
├── config.py             # Application configuration
├── requirements.txt      # Python dependencies
├── core/
│   └── data_fetcher.py   # Stock data fetching module
├── ui/
│   ├── main_window.py    # Main window UI
│   └── dialogs.py        # Dialog windows
├── utils/
│   └── stock_parser.py   # Stock code parsing utilities
├── Whistler.mp3          # Audio file
├── git-push.bat          # Git automation script (Chinese interface)
└── README.md             # Project documentation (Chinese)
```

## Running the Application

### Tkinter Version (Recommended)
```bash
python main_tkinter.py
```

### PySide6 Version
```bash
python main.py
```

### Windows Quick Start
```bash
run.bat
```

## Building Executable

```bash
python build.py
```

Output: `dist/股票监控.exe`

## Stock Code Formats

- **Shanghai A-shares**: 6 digits, e.g., `600519` (Kweichow Moutai)
- **Shenzhen A-shares**: 6 digits, e.g., `000001` (Ping An Bank), `300750` (CATL)
- **Hong Kong stocks**: 4-5 digits + `.HK`, e.g., `00700.HK` (Tencent)
- **US stocks**: Letter codes, e.g., `AAPL` (Apple), `TSLA` (Tesla)

## Git Workflow Automation

The `git-push.bat` script provides an interactive Git workflow for Windows:

1. Run the script: `git-push.bat`
2. Enter a commit message when prompted (Chinese interface)
3. The script automatically executes:
   - `git add .`
   - `git commit -m "<message>"`
   - `git push`

Each step includes error handling.

## Notes

- All UI text and messages are in Chinese
- The script uses UTF-8 encoding (`chcp 65001`) for proper Chinese character display
- Tkinter version uses Python's built-in GUI library (no extra dependencies)
- PySide6 version requires `pip install PySide6`
