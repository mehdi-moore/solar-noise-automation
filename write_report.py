import os
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from datetime import datetime, timedelta

def create_solar_noise_report(dates, freq, peak_pwr_perday, solar_flux_values_canada, missing_dates, filename_flux, filename_pwr, filename_noise):
    # Derive start and end dates from the input list
    start_date = min(dates)
    end_date = max(dates)
    n_rows = len(dates) + 1  # one header row + one data row per date

    # Create a new document
    doc = Document()

    # ------------------- Header -------------------
    heading = doc.add_heading("Solar Noise Report", level=1)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # ------------------- Period covered (with footnote marker) -------------------
    p = doc.add_paragraph()
    p.add_run(f"Period covered: {start_date} -- {end_date}").bold = True

    # ------------------- Measurement location (block quote style) -------------------
    doc.add_paragraph("Measurement location(s):").italic = True
    quote = doc.add_paragraph()
    quote.add_run("HH Wills Physics Laboratory\nAddress: Tyndall Ave, Bristol BS8 1TL\nLat/Long: 51.45886, -2.60219")
    quote.paragraph_format.left_indent = Inches(0.5)

    # ------------------- Summary paragraph -------------------
    doc.add_paragraph("Summary: Peak solar noise values recorded in this period were as follows:")

    # ------------------- Table with column headers + data rows -------------------
    headers = ["Date", "JOINER NSF Peak Power (dBm)", "Time period of event", "F10.7 (SFU)"]

    table = doc.add_table(rows=n_rows, cols=4)
    table.style = 'Table Grid'

    # Fill header row
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = header
        for paragraph in cell.paragraphs:
            paragraph.runs[0].bold = True

    # Fill data rows with actual dates and placeholders for other columns
    for row_idx in range(1, n_rows):
        # Date column gets the actual date from the input list
        table.rows[row_idx].cells[0].text = dates[row_idx - 1]
        # Other columns remain as placeholders (to be filled later)
        table.rows[row_idx].cells[1].text = f"{peak_pwr_perday[row_idx-1]} dBm"  # f"{{{{peak_power_dBm_row{row_idx}}}}}"
        table.rows[row_idx].cells[2].text = f"{{{{time_period_row{row_idx-1}}}}}"
        table.rows[row_idx].cells[3].text = f"{solar_flux_values_canada[row_idx-1]}"


    # ------------------- Daily Mean section with image -------------------
    doc.add_page_break()
    doc.add_heading("Daily Mean", level=2)

    doc.add_picture(filename_flux, width=Inches(6.26))
    caption1 = doc.add_paragraph(f"Figure 1 - Daily mean solar flux: JOINER NSF power measurement (left y-axis) vs F10.7 index (right y-axis), both at {freq/1e6} MHz")
    caption1.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # ------------------- One minute means section with two images -------------------
    doc.add_page_break()
    doc.add_heading("One minute means", level=2)

    doc.add_picture(filename_pwr, width=Inches(5.43))
    caption2 = doc.add_paragraph(f"Figure 2 - Mean power values at {freq/1e6} MHz GHz with 100 MHz frequency span. Recorded every minute.")
    caption2.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_page_break()
    doc.add_picture(filename_noise, width=Inches(4.83))
    caption3 = doc.add_paragraph(f"Figure 3 - Maximum noise floor values at {freq/1e6} MHz with 100 MHz frequency span. Recorded every minute.")
    caption3.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # ------------------- Variation with frequency (heading only) -------------------
    doc.add_heading("Variation with frequency", level=2)

    # ------------------- Footnote text at the end -------------------
    # report missing dates
    formatted_dates = [d.strftime('%d/%m/%y') for d in sorted(set(missing_dates))]
    footnote = doc.add_paragraph()
    footnote.add_run("[^1]: 8/3/26-14/3/26 values are missing as the system was unavailable for use during this period")
    footnote.paragraph_format.left_indent = Inches(0.5)
    footnote.runs[0].font.size = Pt(9)

    # ------------------- Save to "results" folder -------------------
    report_name = f"solar_noise_{start_date}_{end_date}.docx"
    results_dir = "results"
    os.makedirs(results_dir, exist_ok=True)
    file_path = os.path.join(results_dir, report_name)
    if os.path.exists(file_path):
        os.remove(file_path)
    doc.save(file_path)
    print(f"report created: {file_path}")