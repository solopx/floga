# FLogA - Fortinet Log Analyzer

![Python](https://img.shields.io/badge/Python-3.x-blue.svg) ![Tkinter](https://img.shields.io/badge/GUI-Tkinter-green.svg) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A lightweight desktop application developed in Python for viewing, analyzing, and processing Fortinet equipment logs.
It provides a user-friendly interface for security professionals to manage UTM logs without requiring a FortiAnalyzer appliance.

## Key Features

- **Graphical Log Viewer:** Display `.log` or `.txt` files in `key=value` format.
- **Dynamic Search:** Free text across all fields or per field (`field:value`, `field==value`, `field!=value`), combined with `AND`/`OR`. Case-insensitive.
- **Visual Analysis:** Automatic color-coding for critical levels (alert, critical, error) and block actions (deny, block).
- **Live Statistics:** Side panel showing real-time stats (Top Source IPs, Top Actions, and Severity Levels).
- **High Performance:** Dynamic paging system for smooth handling of large files.
- **Record Grouping:** Totals by one or two fields, by count or bytes, with filters from the groups and undo.
- **Insights:** Security analysis of the whole file (scans, exposed services, VPN, IPS, antivirus, etc.), with findings by severity that become filters in one click.
- **Data Export:** Export filtered results to `.csv` (Excel-ready) or `.json`.
- **Detailed Inspection:** Double-click any entry to view all log metadata in a dedicated window.

## Screenshots

![Screenshot 0](/assets/screenshot-00.png)
![Screenshot 1](/assets/screenshot-01.png)
![Screenshot 2](/assets/screenshot-02.png)

## Quick Start

### Executable (Windows)
Download `FLogA.exe` from the [Releases](https://github.com/solopx/floga/releases) page and run it. No Python required. Startup takes a few seconds.

### Prerequisites
* Python 3.x

### Installation & Execution

1. **Clone the Repository**
   
   ```bash
   git clone https://github.com/solopx/floga.git
   ```
   
2. **Browse to the folder**

   ```bash
   cd floga
   ```
   
3. **Install Dependencies**
   
   ```bash
   pip install -r requirements.txt
   ```
   
4. **Run the App**
   
   ```bash
   python src/main.py
   ```

## How to Use

1. **Load Logs**: Click **"Abrir Arquivo"** (Open File) and select a log file (`.log` or `.txt`).
2. **Filtering**: Type a term or an expression, e.g. `dstport==443 AND action:deny`. **"Limpar Filtros"** (Clear Filters) removes the search and the period. Full syntax under **"Ajuda"** (Help).
3. **Sorting**: Click on column headers to sort data in ascending or descending order.
4. **Date/Time Search**: Pick a shortcut under **Período** (last hour, last 6 hours, last 24 hours, last day of the log), always relative to the last entry in the file, or choose **Personalizado...** to enter dates and times (`HH:MM` or `HH:MM:SS`).
5. **Copy**: Right-click on any row to copy the cell value or the selected rows.
6. **Export Data**: Click **"Exportar CSV"** or **"Exportar JSON"** to save the filtered records. The CSV uses `;` so it opens directly in Excel.
7. **Detailed View**: Double-click any log entry to open a pop-up window with its full metadata.
8. **Group By:** In **"Agrupar Registros"** (Group Records), pick a field (optionally a second field and the metric). Double-click opens the group's records; right-click filters, excludes or copies. **"↶ Desfazer filtro"** undoes the last filter.
9. **Insights:** Lists HIGH, MEDIUM and INFO findings (shown as ALTA, MÉDIA, INFO) for the whole file. Click an underlined item to see its records in the table. **"Exportar relatório"** saves a `.txt` report.
10. **Chart Plotting:** Graphs with export capability for better visualization and presentation of the data found.
11. **Statistics**: Use the right-side panel to visualize the most common traffic patterns (Top IPs, Actions, etc.).

## Expected Log Format
The analyzer parses standard key=value log entries, such as:

`date=2023-10-27 time=10:30:00 logid=0000000000 type=traffic subtype=forward srcip=192.168.1.10 srcport=54321 srcintf="port1" dstip=8.8.8.8 dstport=53 dstintf="wan1" policyid=1 action=accept service="dns" utmaction=passthrough sentbyte=123 rcvdbyte=456`

## License
Distributed under the MIT License. See [LICENSE](LICENSE) for more information.

---

Developed by solopx GitHub: https://github.com/solopx/
