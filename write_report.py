import os
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from datetime import datetime, timedelta
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt




def create_solar_noise_report(dates, freq, peak_pwr_perday, peak_pwr_perday_times, solar_flux_values_canada, missing_dates, filename_flux, filename_pwr, filename_noise, filename_mobile_band, filename_sunspot, mobile_band_dt):
    # Derive start and end dates from the input list
    start_date = min(dates)
    end_date = max(dates)
    n_rows = len(dates) + 1  # one header row + one data row per date

    # Create a new document
    doc = Document()

    # Initialize Document
    doc = Document()

    # ------------------- Fancy Title -------------------
    # "Spectral Flux Dynamics" provides a professional, scientific tone 
    title = doc.add_heading("Spectral Flux Dynamics: Solar Noise Characterisation Report", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # ------------------- Project & Producer -------------------
    # Centered metadata for Project JOINER and Smart Internet Lab
    meta_p = doc.add_paragraph()
    meta_p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Project Line
    project_run = meta_p.add_run("Project: JOINER")
    project_run.bold = True
    project_run.font.size = Pt(12)

    # Producer Line
    meta_p.add_run("\n") # Line break
    producer_run = meta_p.add_run("Produced by: Smart Internet Lab")
    producer_run.italic = True
    producer_run.font.size = Pt(11)


    period_p = doc.add_paragraph()
    period_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    period_run = period_p.add_run(f"Period covered: {start_date} -- {end_date}")
    period_run.bold = True

    # ------------------- Location (Optional) -------------------
    # Details for HH Wills Physics Laboratory [cite: 4]
    loc_p = doc.add_paragraph()
    loc_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    loc_run = loc_p.add_run("Location: HH Wills Physics Laboratory, Bristol")
    loc_run.font.size = Pt(10)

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
        table.rows[row_idx].cells[0].text = dates[row_idx - 1]
        table.rows[row_idx].cells[1].text = f"{peak_pwr_perday[row_idx-1]} dBm"
        if peak_pwr_perday_times[row_idx-1] is None:
            table.rows[row_idx].cells[2].text = f"data not available"
        else:
            table.rows[row_idx].cells[2].text = f"{datetime.fromisoformat(peak_pwr_perday_times[row_idx-1]).strftime('%H:%M')}"
        
        table.rows[row_idx].cells[3].text = f"{solar_flux_values_canada[row_idx-1]}"
    max_pwr = max(peak_pwr_perday)
    if max_pwr > -65:
        max_pwr_idx = peak_pwr_perday.index(max_pwr)
        doc.add_paragraph(f"Major solar activity was observed on {dates[max_pwr_idx]} .")
    else:
        doc.add_paragraph("No major solar activity was observed during the period.")

    # ------------------- Daily Mean section with image -------------------
    doc.add_page_break()
    doc.add_picture(filename_sunspot, width=Inches(6.26))
    caption1 = doc.add_paragraph(f"Figure 1 - Daily sunspot (values obtained from www.sidc.be/SILSO/DATA/EISN/EISN_current.csv)")
    caption1.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # ------------------- Daily Mean section with image -------------------
    doc.add_page_break()
    doc.add_heading("Daily Mean", level=2)
    doc.add_picture(filename_flux, width=Inches(6.26))
    caption1 = doc.add_paragraph(f"Figure 2 - Daily mean solar flux: JOINER NSF power measurement (left y-axis) vs F10.7 index (right y-axis), both at {freq/1e6} MHz")
    caption1.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # ------------------- One minute means section with two images -------------------
    doc.add_page_break()
    doc.add_heading("One minute means", level=2)

    doc.add_picture(filename_pwr, width=Inches(7))
    caption2 = doc.add_paragraph(f"Figure 3 - Mean power values at {freq/1e6} MHz with 100 MHz frequency span. Recorded every minute.")
    caption2.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_page_break()
    doc.add_picture(filename_noise, width=Inches(7))
    caption3 = doc.add_paragraph(f"Figure 4 - Maximum/Minimum noise floor values at {freq/1e6} MHz with 100 MHz frequency span. Recorded every minute.")
    caption3.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # ------------------- Variation with frequency (heading only) -------------------
    doc.add_page_break()
    doc.add_heading("Variation with frequency", level=2)
    doc.add_picture(filename_mobile_band, width=Inches(7))
    caption3 = doc.add_paragraph(f"Figure 5 - Max. of noise level at 10 MHz - 2.9 GHz. Recorded at " f"{mobile_band_dt.strftime('%Y-%m-%d %H:%M')}.")
    #caption3 = doc.add_paragraph(f"Figure 4 - Max. of noise level at 10 MHz - 2.9 GHz.")
    caption3.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # ------------------- Save to "results" folder -------------------
    report_name = f"solar_noise_{start_date}_{end_date}.docx"
    results_dir = "results"
    os.makedirs(results_dir, exist_ok=True)
    file_path = os.path.join(results_dir, report_name)
    if os.path.exists(file_path):
        os.remove(file_path)
    doc.save(file_path)
    print(f"report created: {file_path}")