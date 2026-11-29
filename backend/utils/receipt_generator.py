from PIL import Image, ImageDraw, ImageFont
import io
from datetime import datetime

def generate_receipt_image(order_data: dict):
    """Generates a detailed, professional receipt image for a given order."""
    
    # Constants for layout
    WIDTH = 520
    PADDING = 40
    LINE_HEIGHT = 28
    
    # Colors
    bg_color = (255, 255, 255)
    text_color = (40, 40, 40)
    light_gray = (180, 180, 180)
    dark_color = (44, 62, 80)  # #2c3e50
    
    # Calculate height based on items (generous to avoid cutoff)
    num_items = len(order_data.get('items', []))
    estimated_height = 500 + (num_items * 35)
    
    img = Image.new('RGB', (WIDTH, estimated_height), color=bg_color)
    draw = ImageDraw.Draw(img)
    
    # Try to load fonts, fallback to default
    try:
        font_main = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 18)
        font_header = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 34)
        font_sub_header = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 15)
        font_bold = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 20)
        font_grand_total_label = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 22)
        font_grand_total_value = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 30)
        font_small = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 14)
    except:
        font_main = ImageFont.load_default()
        font_header = ImageFont.load_default()
        font_sub_header = ImageFont.load_default()
        font_bold = ImageFont.load_default()
        font_grand_total_label = ImageFont.load_default()
        font_grand_total_value = ImageFont.load_default()
        font_small = ImageFont.load_default()
    
    y = PADDING
    
    # ─── Header Section ───
    # Draw a dark header background
    draw.rectangle([(0, 0), (WIDTH, y + 85)], fill=dark_color)
    
    draw.text((WIDTH // 2, y + 10), "DIGICAFE", fill=(255, 255, 255), font=font_header, anchor="mm")
    draw.text((WIDTH // 2, y + 40), "Digital Cafeteria System", fill=(200, 200, 200), font=font_sub_header, anchor="mm")
    draw.text((WIDTH // 2, y + 62), f"Receipt #{order_data.get('id', 'N/A')}", fill=(236, 240, 241), font=font_main, anchor="mm")
    
    y += 100
    
    # ─── Dashed Separator ───
    for x_pos in range(PADDING, WIDTH - PADDING, 8):
        draw.line([(x_pos, y), (x_pos + 4, y)], fill=light_gray, width=2)
    y += 20
    
    # ─── Customer Info Section ───
    customer_name = order_data.get('customer_name', 'Guest')
    date_str = order_data.get('created_at', datetime.now().strftime("%Y-%m-%d %H:%M"))
    pm = order_data.get('payment_method', 'CASH')
    pm_str = pm.value if hasattr(pm, 'value') else str(pm)
    payment_method = pm_str.upper()
    
    draw.text((PADDING, y), f"Customer: {customer_name}", fill=text_color, font=font_main)
    y += LINE_HEIGHT
    
    draw.text((PADDING, y), f"Date: {date_str}", fill=text_color, font=font_main)
    y += LINE_HEIGHT
    
    draw.text((PADDING, y), f"Payment: {payment_method}", fill=text_color, font=font_main)
    y += 40
    
    # ─── Items Table ───
    # Table header
    col_item = PADDING
    col_qty = 240
    col_price = 330
    col_total = 420
    
    draw.text((col_item, y), "Item", fill=dark_color, font=font_bold)
    draw.text((col_qty, y), "Qty", fill=dark_color, font=font_bold)
    draw.text((col_price, y), "Price", fill=dark_color, font=font_bold)
    draw.text((col_total, y), "Total", fill=dark_color, font=font_bold)
    y += 8
    draw.line([(PADDING, y + 18), (WIDTH - PADDING, y + 18)], fill=dark_color, width=2)
    y += 28
    
    # Item rows
    items = order_data.get('items', [])
    for item in items:
        name = item.get('menu_item_name', 'Unknown')
        qty = item.get('quantity', 0)
        price = item.get('price_at_order', 0.0)
        total = qty * price
        
        # Truncate long names
        if len(name) > 16:
            name = name[:13] + "..."
        
        draw.text((col_item, y), name, fill=text_color, font=font_main)
        draw.text((col_qty + 10, y), str(qty), fill=text_color, font=font_main)
        draw.text((col_price, y), f"\u20b9{price:.2f}", fill=text_color, font=font_main)
        draw.text((col_total, y), f"\u20b9{total:.2f}", fill=text_color, font=font_main)
        y += LINE_HEIGHT + 4
    
    y += 10
    
    # ─── Dashed Separator ───
    for x_pos in range(PADDING, WIDTH - PADDING, 8):
        draw.line([(x_pos, y), (x_pos + 4, y)], fill=light_gray, width=2)
    y += 25
    
    # ─── Grand Total Section ───
    total_amount = order_data.get('total_amount', 0.0)
    draw.text((WIDTH // 2, y), "Grand Total:", fill=dark_color, font=font_grand_total_label, anchor="mm")
    y += 32
    draw.text((WIDTH // 2, y), f"\u20b9{total_amount:.2f}", fill=dark_color, font=font_grand_total_value, anchor="mm")
    y += 45
    
    # ─── Pickup Time ───
    pickup_time = order_data.get('pickup_time')
    if pickup_time:
        draw.text((PADDING, y), f"Pickup Time: {pickup_time}", fill=text_color, font=font_main)
        y += LINE_HEIGHT + 10
    
    # ─── Footer Separator ───
    draw.line([(PADDING + 40, y), (WIDTH - PADDING - 40, y)], fill=light_gray, width=1)
    y += 15
    
    # ─── Footer ───
    draw.text((WIDTH // 2, y), "Thank you for choosing", fill=(150, 150, 150), font=font_small, anchor="mm")
    y += 18
    draw.text((WIDTH // 2, y), "Digital Cafeteria!", fill=(150, 150, 150), font=font_small, anchor="mm")
    y += 30
    
    # Crop to content
    img = img.crop((0, 0, WIDTH, y))
    
    # Convert image to bytes
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return buf
