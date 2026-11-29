import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
import io
import enum

# Default credentials provided by the user
EMAIL_USER = os.environ.get("EMAIL_USER", "ammycafe71@gmail.com")
EMAIL_PASS = os.environ.get("EMAIL_PASS", "rxks ztim kqgs lhbb")
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587

def send_email(to_email: str, subject: str, body: str, attachments: list = None):
    """Generic function to send an email using smtplib."""
    if attachments is None:
        attachments = []
        
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_USER
        msg['To'] = to_email
        msg['Subject'] = subject

        msg.attach(MIMEText(body, 'html'))

        # Add image attachments
        for buffer, filename in attachments:
            image = MIMEImage(buffer.read())
            image.add_header('Content-Disposition', 'attachment', filename=filename)
            msg.attach(image)

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(EMAIL_USER, EMAIL_PASS)
            server.send_message(msg)
        
        print(f"Email sent successfully to {to_email}")
        return True
    except Exception as e:
        print(f"Failed to send email to {to_email}: {e}")
        return False

def send_welcome_email(user_email: str, full_name: str):
    subject = "Welcome to Digital Cafeteria!"
    body = f"""
    <html>
    <body>
        <h2>Welcome, {full_name}!</h2>
        <p>Thank you for registering with Digital Cafeteria. We are excited to have you on board.</p>
        <p>You can now browse our menu and place orders online.</p>
        <br>
        <p>Best regards,<br>Digital Cafeteria Team</p>
    </body>
    </html>
    """
    return send_email(user_email, subject, body)

def _build_order_bill_html(order_data: dict) -> str:
    """Build a detailed, beautifully styled HTML bill for embedding in the email body."""
    
    items = order_data.get('items', [])
    order_id = order_data.get('id', 'N/A')
    customer_name = order_data.get('customer_name', 'Guest')
    date_str = order_data.get('created_at', 'N/A')
    
    # Handle Enum or string for payment method
    pm = order_data.get('payment_method', 'CASH')
    pm_str = pm.value if hasattr(pm, 'value') else str(pm)
    payment_method = pm_str.upper()
    
    total_amount = order_data.get('total_amount', 0.0)
    pickup_time = order_data.get('pickup_time', '')
    
    # Build item rows
    item_rows = ""
    for item in items:
        name = item.get('menu_item_name', 'Unknown')
        qty = item.get('quantity', 0)
        price = item.get('price_at_order', 0.0)
        item_total = qty * price
        item_rows += f"""
        <tr>
            <td style="padding: 8px 12px; border-bottom: 1px solid #eee; font-family: 'Courier New', Courier, monospace; font-size: 14px; color: #333;">{name}</td>
            <td style="padding: 8px 12px; border-bottom: 1px solid #eee; font-family: 'Courier New', Courier, monospace; font-size: 14px; color: #333; text-align: center;">{qty}</td>
            <td style="padding: 8px 12px; border-bottom: 1px solid #eee; font-family: 'Courier New', Courier, monospace; font-size: 14px; color: #333; text-align: right;">&#8377;{price:.2f}</td>
            <td style="padding: 8px 12px; border-bottom: 1px solid #eee; font-family: 'Courier New', Courier, monospace; font-size: 14px; color: #333; text-align: right;">&#8377;{item_total:.2f}</td>
        </tr>
        """
    
    # Pickup time section
    pickup_html = ""
    if pickup_time:
        pickup_html = f"""
        <tr>
            <td colspan="4" style="padding: 10px 12px; font-family: 'Courier New', Courier, monospace; font-size: 13px; color: #555;">
                <strong>Pickup Time:</strong> {pickup_time}
            </td>
        </tr>
        """
    
    bill_html = f"""
    <table width="100%" cellpadding="0" cellspacing="0" style="max-width: 520px; margin: 20px auto; border: 2px solid #2c3e50; border-radius: 8px; background-color: #ffffff; font-family: 'Courier New', Courier, monospace;">
        <!-- Header -->
        <tr>
            <td colspan="4" style="background: linear-gradient(135deg, #2c3e50, #34495e); padding: 20px; text-align: center; border-radius: 6px 6px 0 0;">
                <div style="font-size: 28px; font-weight: bold; color: #ffffff; letter-spacing: 6px; font-family: 'Courier New', Courier, monospace;">DIGICAFE</div>
                <div style="font-size: 13px; color: #bdc3c7; margin-top: 4px;">Digital Cafeteria System</div>
                <div style="font-size: 15px; color: #ecf0f1; margin-top: 8px; font-weight: bold;">Receipt #{order_id}</div>
            </td>
        </tr>
        
        <!-- Separator -->
        <tr>
            <td colspan="4" style="padding: 0 12px;">
                <hr style="border: none; border-top: 2px dashed #bdc3c7; margin: 0;">
            </td>
        </tr>
        
        <!-- Customer Info -->
        <tr>
            <td colspan="4" style="padding: 14px 20px;">
                <table width="100%" cellpadding="0" cellspacing="0">
                    <tr>
                        <td style="font-family: 'Courier New', Courier, monospace; font-size: 14px; color: #333; padding: 4px 0;">
                            <strong>Customer:</strong> {customer_name}
                        </td>
                    </tr>
                    <tr>
                        <td style="font-family: 'Courier New', Courier, monospace; font-size: 14px; color: #333; padding: 4px 0;">
                            <strong>Date:</strong> {date_str}
                        </td>
                    </tr>
                    <tr>
                        <td style="font-family: 'Courier New', Courier, monospace; font-size: 14px; color: #333; padding: 4px 0;">
                            <strong>Payment:</strong> {payment_method}
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
        
        <!-- Separator -->
        <tr>
            <td colspan="4" style="padding: 0 12px;">
                <hr style="border: none; border-top: 1px solid #ddd; margin: 0;">
            </td>
        </tr>
        
        <!-- Items Header -->
        <tr style="background-color: #f8f9fa;">
            <td style="padding: 10px 12px; font-family: 'Courier New', Courier, monospace; font-size: 13px; font-weight: bold; color: #2c3e50; border-bottom: 2px solid #2c3e50;">Item</td>
            <td style="padding: 10px 12px; font-family: 'Courier New', Courier, monospace; font-size: 13px; font-weight: bold; color: #2c3e50; text-align: center; border-bottom: 2px solid #2c3e50;">Qty</td>
            <td style="padding: 10px 12px; font-family: 'Courier New', Courier, monospace; font-size: 13px; font-weight: bold; color: #2c3e50; text-align: right; border-bottom: 2px solid #2c3e50;">Price</td>
            <td style="padding: 10px 12px; font-family: 'Courier New', Courier, monospace; font-size: 13px; font-weight: bold; color: #2c3e50; text-align: right; border-bottom: 2px solid #2c3e50;">Total</td>
        </tr>
        
        <!-- Item Rows -->
        {item_rows}
        
        <!-- Dashed Separator -->
        <tr>
            <td colspan="4" style="padding: 5px 12px;">
                <hr style="border: none; border-top: 2px dashed #bdc3c7; margin: 0;">
            </td>
        </tr>
        
        <!-- Grand Total -->
        <tr>
            <td colspan="4" style="padding: 15px 20px; text-align: center;">
                <div style="font-family: 'Courier New', Courier, monospace; font-size: 16px; color: #555;">Grand Total:</div>
                <div style="font-family: 'Courier New', Courier, monospace; font-size: 28px; font-weight: bold; color: #2c3e50; margin-top: 4px;">&#8377;{total_amount:.2f}</div>
            </td>
        </tr>
        
        <!-- Pickup Time -->
        {pickup_html}
        
        <!-- Footer -->
        <tr>
            <td colspan="4" style="background-color: #f8f9fa; padding: 12px; text-align: center; border-radius: 0 0 6px 6px;">
                <div style="font-family: 'Courier New', Courier, monospace; font-size: 12px; color: #999;">Thank you for choosing Digital Cafeteria!</div>
            </td>
        </tr>
    </table>
    """
    return bill_html


def send_order_confirmation(user_email: str, order_data: dict):
    subject = f"Order Confirmation - Receipt #{order_data.get('id')}"
    
    # Generate receipt image
    from . import receipt_generator
    receipt_buf = receipt_generator.generate_receipt_image(order_data)
    
    # Build the detailed HTML bill
    bill_html = _build_order_bill_html(order_data)
    
    body = f"""
    <html>
    <head>
        <meta charset="UTF-8">
    </head>
    <body style="margin: 0; padding: 0; background-color: #f4f4f4; font-family: Arial, sans-serif;">
        <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f4f4f4; padding: 20px;">
            <tr>
                <td align="center">
                    <table width="600" cellpadding="0" cellspacing="0" style="background-color: #ffffff; border-radius: 10px; overflow: hidden; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                        
                        <!-- Top Banner -->
                        <tr>
                            <td style="background: linear-gradient(135deg, #27ae60, #2ecc71); padding: 25px; text-align: center;">
                                <div style="font-size: 24px; font-weight: bold; color: #fff;">&#10003; Order Confirmed!</div>
                                <div style="font-size: 14px; color: #d5f5e3; margin-top: 6px;">Your order has been placed successfully</div>
                            </td>
                        </tr>
                        
                        <!-- Greeting -->
                        <tr>
                            <td style="padding: 20px 30px 5px;">
                                <p style="font-size: 15px; color: #333; margin: 0;">
                                    Dear <strong>{order_data.get('customer_name', 'Customer')}</strong>,
                                </p>
                                <p style="font-size: 14px; color: #555; margin-top: 8px;">
                                    Thank you for your order! Here is your detailed bill:
                                </p>
                            </td>
                        </tr>
                        
                        <!-- Detailed Bill -->
                        <tr>
                            <td style="padding: 10px 15px;">
                                {bill_html}
                            </td>
                        </tr>
                        
                        <!-- Receipt Attachment Note -->
                        <tr>
                            <td style="padding: 10px 30px 20px;">
                                <p style="font-size: 13px; color: #888; text-align: center; margin: 0;">
                                    &#128206; A receipt image is also attached to this email for your records.
                                </p>
                            </td>
                        </tr>
                        
                        <!-- Footer -->
                        <tr>
                            <td style="background-color: #2c3e50; padding: 15px; text-align: center;">
                                <div style="font-size: 13px; color: #bdc3c7;">Digital Cafeteria &bull; Serving fresh & fast</div>
                            </td>
                        </tr>
                        
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """
    
    attachments = [(receipt_buf, f"receipt_{order_data.get('id')}.png")]
    return send_email(user_email, subject, body, attachments=attachments)

def send_order_cancellation(user_email: str, order_id: int, order_data: dict = None):
    subject = f"Order Cancelled - #{order_id}"
    
    # Build cancellation details
    details_html = ""
    if order_data:
        bill_html = _build_order_bill_html(order_data)
        refund_amount = order_data.get('refund_amount', 0)
        refund_html = ""
        if refund_amount > 0:
            refund_html = f"""
            <tr>
                <td style="padding: 10px 30px;">
                    <div style="background-color: #fff3cd; border: 1px solid #ffc107; border-radius: 6px; padding: 12px; text-align: center;">
                        <div style="font-size: 14px; color: #856404; font-weight: bold;">Refund Amount: &#8377;{refund_amount:.2f}</div>
                        <div style="font-size: 12px; color: #856404; margin-top: 4px;">The refund will be processed shortly.</div>
                    </div>
                </td>
            </tr>
            """
        details_html = f"""
        <!-- Bill Details -->
        <tr>
            <td style="padding: 10px 15px;">
                {bill_html}
            </td>
        </tr>
        {refund_html}
        """
    
    body = f"""
    <html>
    <head>
        <meta charset="UTF-8">
    </head>
    <body style="margin: 0; padding: 0; background-color: #f4f4f4; font-family: Arial, sans-serif;">
        <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f4f4f4; padding: 20px;">
            <tr>
                <td align="center">
                    <table width="600" cellpadding="0" cellspacing="0" style="background-color: #ffffff; border-radius: 10px; overflow: hidden; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                        
                        <!-- Top Banner -->
                        <tr>
                            <td style="background: linear-gradient(135deg, #e74c3c, #c0392b); padding: 25px; text-align: center;">
                                <div style="font-size: 24px; font-weight: bold; color: #fff;">&#10007; Order Cancelled</div>
                                <div style="font-size: 14px; color: #fadbd8; margin-top: 6px;">Order #{order_id} has been cancelled</div>
                            </td>
                        </tr>
                        
                        <!-- Message -->
                        <tr>
                            <td style="padding: 20px 30px;">
                                <p style="font-size: 14px; color: #555;">
                                    Your order <strong>#{order_id}</strong> has been cancelled successfully. 
                                    If any refund is applicable, it will be processed shortly.
                                </p>
                            </td>
                        </tr>
                        
                        {details_html}
                        
                        <!-- Footer Message -->
                        <tr>
                            <td style="padding: 10px 30px 20px;">
                                <p style="font-size: 14px; color: #555; text-align: center;">
                                    We hope to serve you again soon!
                                </p>
                            </td>
                        </tr>
                        
                        <!-- Footer -->
                        <tr>
                            <td style="background-color: #2c3e50; padding: 15px; text-align: center;">
                                <div style="font-size: 13px; color: #bdc3c7;">Digital Cafeteria &bull; Serving fresh & fast</div>
                            </td>
                        </tr>
                        
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """
    return send_email(user_email, subject, body)

def send_overtime_cancellation(user_email: str, order_id: int, order_data: dict = None):
    subject = f"Order Cancelled (Overtime) - #{order_id}"
    
    # Build cancellation details
    details_html = ""
    if order_data:
        bill_html = _build_order_bill_html(order_data)
        refund_amount = order_data.get('refund_amount', 0)
        
        details_html = f"""
        <!-- Overtime Message -->
        <tr>
            <td style="padding: 10px 30px;">
                <div style="background-color: #fff3cd; border: 1px solid #ffc107; border-radius: 6px; padding: 15px; text-align: left;">
                    <div style="font-size: 15px; color: #856404; font-weight: bold; margin-bottom: 5px;">⏰ Pickup Time Expired</div>
                    <div style="font-size: 13px; color: #856404;">
                        Your order was cancelled because the pickup time was exceeded. 
                        As per our policy, a 50% refund has been processed to your account.
                    </div>
                </div>
            </td>
        </tr>
        
        <!-- Bill Details -->
        <tr>
            <td style="padding: 10px 15px;">
                {bill_html}
            </td>
        </tr>
        
        <!-- Refund Summary -->
        <tr>
            <td style="padding: 10px 30px;">
                <div style="background-color: #eef2ff; border: 1px solid #4f46e5; border-radius: 6px; padding: 15px; text-align: center;">
                    <div style="font-size: 16px; color: #4f46e5; font-weight: bold;">Refund Amount: &#8377;{refund_amount:.2f}</div>
                    <div style="font-size: 12px; color: #4f46e5; margin-top: 4px;">Successfully processed to your original payment method.</div>
                </div>
            </td>
        </tr>
        """
    
    body = f"""
    <html>
    <head>
        <meta charset="UTF-8">
    </head>
    <body style="margin: 0; padding: 0; background-color: #f4f4f4; font-family: Arial, sans-serif;">
        <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f4f4f4; padding: 20px;">
            <tr>
                <td align="center">
                    <table width="600" cellpadding="0" cellspacing="0" style="background-color: #ffffff; border-radius: 10px; overflow: hidden; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                        
                        <!-- Top Banner -->
                        <tr>
                            <td style="background: linear-gradient(135deg, #e74c3c, #c0392b); padding: 25px; text-align: center;">
                                <div style="font-size: 24px; font-weight: bold; color: #fff;">&#10007; Order Cancelled</div>
                                <div style="font-size: 14px; color: #fadbd8; margin-top: 6px;">Order #{order_id} (Timeout)</div>
                            </td>
                        </tr>
                        
                        <!-- Message -->
                        <tr>
                            <td style="padding: 20px 30px 10px;">
                                <p style="font-size: 14px; color: #555; margin: 0;">
                                    Dear <strong>{order_data.get('customer_name', 'Customer')}</strong>,
                                </p>
                                <p style="font-size: 14px; color: #555; margin-top: 10px;">
                                    We're sorry, but your order <strong>#{order_id}</strong> was cancelled automatically as the pickup window has passed.
                                </p>
                            </td>
                        </tr>
                        
                        {details_html}
                        
                        <!-- Footer Message -->
                        <tr>
                            <td style="padding: 20px 30px 20px;">
                                <p style="font-size: 13px; color: #888; text-align: center; margin: 0;">
                                    If you have any questions, please contact our support team.
                                </p>
                            </td>
                        </tr>
                        
                        <!-- Footer -->
                        <tr>
                            <td style="background-color: #2c3e50; padding: 15px; text-align: center;">
                                <div style="font-size: 13px; color: #bdc3c7;">Digital Cafeteria &bull; Serving fresh & fast</div>
                            </td>
                        </tr>
                        
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """
    return send_email(user_email, subject, body)
