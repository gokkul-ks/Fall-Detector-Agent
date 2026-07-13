import os
import csv
import io
from datetime import datetime
from database.database import get_incidents, get_db_connection
from utils.logger import get_logger

logger = get_logger("reports")

# ReportLab imports for PDF generation
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    from reportlab.lib.units import inch
except ImportError:
    SimpleDocTemplate = None

def generate_csv_report(username: str = "") -> str:
    """
    Retrieves all incidents and compiles them into a CSV formatted string.
    """
    logger.info(f"Generating CSV incident summary report for user '{username}'...")
    incidents = get_incidents(username=username)
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        "Incident ID", "Timestamp", "Location", "Confidence", 
        "Alert Sent", "Resolved", "False Alarm", "Remarks"
    ])
    
    # Write rows
    for inc in incidents:
        # Convert timestamp to human readable format
        try:
            dt = datetime.fromisoformat(inc["timestamp"])
            time_str = dt.strftime("%Y-%m-%d %I:%M:%S %p")
        except Exception:
            time_str = inc["timestamp"]
            
        writer.writerow([
            inc["id"],
            time_str,
            inc["location"],
            f"{inc['confidence'] * 100:.1f}%",
            "Yes" if inc["alert_sent"] else "No",
            "Yes" if inc["resolved"] else "No",
            "Yes" if inc["false_alarm"] else "No",
            inc["remarks"] or ""
        ])
        
    logger.info(f"CSV report successfully built. Row count: {len(incidents)}")
    return output.getvalue()

def generate_pdf_report(output_path: str, username: str = "") -> bool:
    """
    Generates a formal PDF summary report using ReportLab.
    Saves the PDF to output_path.
    """
    if SimpleDocTemplate is None:
        logger.error("ReportLab library not installed. Cannot generate PDF.")
        return False
        
    logger.info(f"Generating PDF incident summary report for user '{username}' at: {output_path}...")
    
    try:
        # Fetch data
        incidents = get_incidents(username=username)
        
        # Calculate summary statistics
        total_incidents = len(incidents)
        false_alarms = sum(1 for inc in incidents if inc["false_alarm"] == 1)
        resolved = sum(1 for inc in incidents if inc["resolved"] == 1)
        active_falls = total_incidents - false_alarms
        
        # Create document
        doc = SimpleDocTemplate(
            output_path,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )
        
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            name="TitleStyle",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=22,
            textColor=colors.HexColor("#1e3cb8"), # Hospital Blue
            spaceAfter=15
        )
        
        subtitle_style = ParagraphStyle(
            name="SubtitleStyle",
            parent=styles["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=10,
            textColor=colors.gray,
            spaceAfter=25
        )
        
        h2_style = ParagraphStyle(
            name="Heading2Style",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=14,
            textColor=colors.HexColor("#1c3491"),
            spaceBefore=15,
            spaceAfter=10
        )
        
        body_style = styles["BodyText"]
        
        story = []
        
        # 1. Header Section
        story.append(Paragraph("AI-Based Intelligent Fall Detection System", title_style))
        story.append(Paragraph(
            f"Official Incident Log Summary Report | Generated on: {datetime.now().strftime('%Y-%m-%d %I:%M %p')}",
            subtitle_style
        ))
        story.append(Spacer(1, 10))
        
        # 2. Key Statistics Table
        story.append(Paragraph("System Telemetry Summary", h2_style))
        stats_data = [
            [Paragraph("<b>Metric</b>", body_style), Paragraph("<b>Value</b>", body_style)],
            ["Total Registered Incidents", str(total_incidents)],
            ["Confirmed Falls (True Positives)", str(active_falls)],
            ["False Alarms Rejected", str(false_alarms)],
            ["Resolved Events Logged", str(resolved)]
        ]
        
        stats_table = Table(stats_data, colWidths=[3.0 * inch, 3.0 * inch])
        stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#eef5ff")),
            ('TEXTCOLOR', (0,0), (-1,0), colors.HexColor("#1c3491")),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0,0), (-1,0), 6),
            ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#dbe7ff")),
            ('TOPPADDING', (0,1), (-1,-1), 6),
            ('BOTTOMPADDING', (0,1), (-1,-1), 6),
        ]))
        story.append(stats_table)
        story.append(Spacer(1, 20))
        
        # 3. Incident History Log
        story.append(Paragraph("Recent Fall Incidents Log", h2_style))
        
        # Define table columns & headers
        incident_headers = [
            Paragraph("<b>ID</b>", body_style),
            Paragraph("<b>Date/Time</b>", body_style),
            Paragraph("<b>Location</b>", body_style),
            Paragraph("<b>Confidence</b>", body_style),
            Paragraph("<b>Alert</b>", body_style),
            Paragraph("<b>Status</b>", body_style)
        ]
        
        table_data = [incident_headers]
        
        # Populate table rows
        for inc in incidents[:20]: # Limit to last 20 for printable PDF layout limits
            try:
                dt = datetime.fromisoformat(inc["timestamp"])
                dt_str = dt.strftime("%y-%m-%d %H:%M")
            except Exception:
                dt_str = inc["timestamp"][:16]
                
            status = "Resolved" if inc["resolved"] else "Active"
            if inc["false_alarm"]:
                status = "False Alarm"
                
            table_data.append([
                f"#INC-{inc['id']}",
                dt_str,
                inc["location"],
                f"{inc['confidence'] * 100:.0f}%",
                "Sent" if inc["alert_sent"] else "No",
                status
            ])
            
        col_widths = [0.8 * inch, 1.6 * inch, 1.8 * inch, 1.0 * inch, 0.8 * inch, 1.2 * inch]
        log_table = Table(table_data, colWidths=col_widths)
        log_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1c3491")),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0,0), (-1,0), 6),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cccccc")),
            ('FONTSIZE', (0,0), (-1,-1), 9),
            ('TOPPADDING', (0,1), (-1,-1), 4),
            ('BOTTOMPADDING', (0,1), (-1,-1), 4),
        ]))
        story.append(log_table)
        
        if len(incidents) > 20:
            story.append(Spacer(1, 10))
            story.append(Paragraph(f"<i>* Showing latest 20 of {len(incidents)} incidents. See full CSV report for complete record.</i>", body_style))
            
        # Build document
        doc.build(story)
        logger.info("PDF report generated successfully.")
        return True
        
    except Exception as e:
        logger.error(f"Failed to generate PDF report: {e}")
        return False
