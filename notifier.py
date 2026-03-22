import csv
import io
import logging
import smtplib
from email.message import EmailMessage
from config import ENABLE_EMAIL_NOTIFICATIONS, SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, EMAIL_SENDER, EMAIL_RECIPIENT

logger = logging.getLogger("IngotServer")

def send_csv_email(batch_data):
    """
    Converts a JSON payload into a flat CSV format in-memory, 
    attaches it to a native MIME email, and dispatches it via SMTP.
    """
    if not ENABLE_EMAIL_NOTIFICATIONS:
        return
        
    try:
        container = batch_data.get("container", "UNKNOWN")
        total = batch_data.get("total_barcodes", 0)
        start_time = batch_data.get("scan_start", "")
        end_time = batch_data.get("scan_end", "")
        barcodes = batch_data.get("barcodes", [])
        
        # 1. Generate CSV in-memory using StringIO
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write Header Row
        writer.writerow(["Container_Number", "Barcode", "Scan_Start", "Scan_End"])
        
        # Write Data Body (Flat Structure)
        for barcode in barcodes:
            writer.writerow([container, barcode, start_time, end_time])
            
        csv_content = output.getvalue()
        
        # 2. Construct Native Email
        msg = EmailMessage()
        msg['Subject'] = f"Scan Export: {container} ({total} Items)"
        msg['From'] = EMAIL_SENDER
        msg['To'] = EMAIL_RECIPIENT
        
        msg.set_content(f"Attached is the automated CSV export for container {container} containing {total} uniquely scanned items.\r\n\r\nScan Start: {start_time}\r\nScan End: {end_time}\r\n\r\n-- Ingot Scanner TCP Server")
        
        # Attach the CSV dynamically
        msg.add_attachment(
            csv_content.encode('utf-8'),
            maintype='text',
            subtype='csv',
            filename=f"{container}_export.csv"
        )
        
        # 3. Connect and send via native SMTP (Defaults to EC2 localhost)
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            # server.starttls() # Uncomment if relay explicitly demands encryption (e.g., port 587)
            if SMTP_USERNAME and SMTP_PASSWORD:
                server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.send_message(msg)
            
        logger.info(f"EMAIL SENT WITH CSV ATTACHMENT: {container} -> {EMAIL_RECIPIENT}")
        
    except Exception as e:
        logger.error(f"EMAIL CSV EXPORT FAILURE: {e}")
