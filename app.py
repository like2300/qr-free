import os
import tempfile
from flask import Flask, request, jsonify, render_template, send_file
from werkzeug.utils import secure_filename
import segno
from PIL import Image
import io
import base64

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'svg'}
ALLOWED_FORMATS = {'png', 'svg', 'pdf'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def is_safe_svg(content):
    """Basic SVG sanitization to prevent malicious code"""
    dangerous_tags = ['<script', '<iframe', '<object', '<embed', '<form']
    content_lower = content.lower()
    for tag in dangerous_tags:
        if tag in content_lower:
            return False
    return True

def create_qr_code(content, **kwargs):
    """Create QR code with customization options"""
    
    # Create base QR code
    qr = segno.make(content, error='h')  # Use high error correction by default
    
    # Get customization options
    color_modules = kwargs.get('color_modules', '#000000')
    color_background = kwargs.get('color_background', '#FFFFFF')
    scale = kwargs.get('scale', 10)
    border = kwargs.get('border', 1)
    module_shape = kwargs.get('module_shape', 'square')  # square, circle, rounded
    logo_image = kwargs.get('logo_image', None)
    logo_scale = kwargs.get('logo_scale', 0.2)
    
    # Define output format
    output_format = kwargs.get('output_format', 'png')
    
    # Create the QR code
    if output_format == 'svg':
        # For SVG output
        output = io.BytesIO()
        
        # Define SVG customization
        dark_color = color_modules
        light_color = color_background
        
        # Create SVG with custom colors
        qr.save(
            output, 
            kind='svg', 
            dark=dark_color, 
            light=light_color,
            scale=scale,
            border=border
        )
        
        output.seek(0)
        return output
        
    elif output_format == 'pdf':
        # For PDF output
        output = io.BytesIO()
        
        # Convert to PNG first then to PDF using Pillow
        img_buffer = io.BytesIO()
        qr.save(img_buffer, kind='png', dark=color_modules, light=color_background, scale=scale, border=border)
        img_buffer.seek(0)
        
        # Open as PIL Image and convert to PDF
        img = Image.open(img_buffer)
        
        # If logo is provided, add it
        if logo_image:
            # Process logo
            logo = Image.open(logo_image)
            # Convert to RGBA if needed
            if logo.mode != 'RGBA':
                logo = logo.convert('RGBA')
            
            # Calculate logo size
            qr_width, qr_height = img.size
            logo_size = min(qr_width, qr_height) * logo_scale
            logo.thumbnail((int(logo_size), int(logo_size)), Image.Resampling.LANCZOS)
            
            # Calculate position (center)
            logo_pos = ((qr_width - logo.size[0]) // 2, (qr_height - logo.size[1]) // 2)
            
            # Create a new image with the same size as the QR code
            final_img = Image.new('RGBA', img.size, (255, 255, 255, 0))
            final_img.paste(img, (0, 0))
            final_img.paste(logo, logo_pos, mask=logo)
            
            # Convert back to RGB for PDF
            img = final_img.convert('RGB')
        
        img.save(output, format='PDF')
        output.seek(0)
        return output
        
    else:  # PNG default
        # For PNG output
        output = io.BytesIO()
        
        # Save QR as PNG
        qr.save(output, kind='png', dark=color_modules, light=color_background, scale=scale, border=border)
        output.seek(0)
        
        # If logo is provided, add it to the PNG
        if logo_image:
            img = Image.open(output)
            
            # Process logo
            logo = Image.open(logo_image)
            # Convert to RGBA if needed
            if logo.mode != 'RGBA':
                logo = logo.convert('RGBA')
            
            # Calculate logo size
            qr_width, qr_height = img.size
            logo_size = min(qr_width, qr_height) * logo_scale
            logo.thumbnail((int(logo_size), int(logo_size)), Image.Resampling.LANCZOS)
            
            # Calculate position (center)
            logo_pos = ((qr_width - logo.size[0]) // 2, (qr_height - logo.size[1]) // 2)
            
            # Create a new image with the same size as the QR code
            final_img = Image.new('RGBA', img.size, (255, 255, 255, 0))
            final_img.paste(img, (0, 0))
            final_img.paste(logo, logo_pos, mask=logo)
            
            # Convert back to RGB and save to output buffer
            final_img = final_img.convert('RGB')
            output = io.BytesIO()
            final_img.save(output, format='PNG')
            output.seek(0)
        
        return output

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/generate', methods=['POST'])
def generate_qr():
    try:
        # Get form data
        content = request.form.get('content', '')
        content_type = request.form.get('content_type', 'text')
        color_modules = request.form.get('color_modules', '#000000')
        color_background = request.form.get('color_background', '#FFFFFF')
        output_format = request.form.get('output_format', 'png')
        scale = int(request.form.get('scale', 10))
        border = int(request.form.get('border', 1))
        module_shape = request.form.get('module_shape', 'square')
        logo_scale = float(request.form.get('logo_scale', 0.2))
        
        # Process content based on type
        if content_type == 'url':
            # Add protocol if missing
            if not content.startswith(('http://', 'https://')):
                content = 'https://' + content
        elif content_type == 'email':
            # Format as email
            content = 'mailto:' + content
        elif content_type == 'tel':
            # Format as phone number
            content = 'tel:' + content
        elif content_type == 'sms':
            # Format as SMS
            content = 'sms:' + content
        elif content_type == 'wifi':
            # Format as WiFi setup (WIFI:T:WPA;S:network_name;P:password;;)
            ssid = request.form.get('wifi_ssid', '')
            password = request.form.get('wifi_password', '')
            hidden = request.form.get('wifi_hidden', 'false')
            encryption = request.form.get('wifi_encryption', 'WPA')
            content = 'WIFI:T:' + encryption + ';S:' + ssid + ';P:' + password + ';H:' + hidden + ';'
        elif content_type == 'geo':
            # Format as geo location (geo:lat,lon)
            lat = request.form.get('geo_lat', '0')
            lon = request.form.get('geo_lon', '0')
            content = 'geo:' + lat + ',' + lon
        elif content_type == 'vcard':
            # Basic vCard format
            name = request.form.get('vcard_name', 'John Doe')
            org = request.form.get('vcard_org', '')
            phone = request.form.get('vcard_phone', '')
            email = request.form.get('vcard_email', '')
            url = request.form.get('vcard_url', '')
            content = 'BEGIN:VCARD\\nVERSION:3.0\\nFN:' + name + '\\nORG:' + org + '\\nTEL:' + phone + '\\nEMAIL:' + email + '\\nURL:' + url + '\\nEND:VCARD'
        
        # Validate format
        if output_format not in ALLOWED_FORMATS:
            return jsonify({'error': 'Invalid output format'}), 400
        
        # Process logo if provided
        logo_image = None
        if 'logo' in request.files:
            logo_file = request.files['logo']
            if logo_file and logo_file.filename != '':
                if not allowed_file(logo_file.filename):
                    return jsonify({'error': 'Invalid logo file type'}), 400
                
                # Read logo file
                logo_data = logo_file.read()
                
                # If SVG, perform basic sanitization
                if logo_file.filename.lower().endswith('.svg'):
                    if not is_safe_svg(logo_data.decode('utf-8')):
                        return jsonify({'error': 'SVG file contains unsafe content'}), 400
                
                logo_image = io.BytesIO(logo_data)
        
        # Create QR code
        qr_output = create_qr_code(
            content=content,
            color_modules=color_modules,
            color_background=color_background,
            scale=scale,
            border=border,
            module_shape=module_shape,
            logo_image=logo_image,
            logo_scale=logo_scale,
            output_format=output_format
        )
        
        # Determine the appropriate content type and filename
        if output_format == 'svg':
            return send_file(qr_output, mimetype='image/svg+xml', as_attachment=True, download_name='qrcode.' + output_format)
        elif output_format == 'pdf':
            return send_file(qr_output, mimetype='application/pdf', as_attachment=True, download_name='qrcode.' + output_format)
        else:  # png
            return send_file(qr_output, mimetype='image/png', as_attachment=True, download_name='qrcode.' + output_format)
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/preview', methods=['POST'])
def preview_qr():
    try:
        # Get form data for preview
        content = request.form.get('content', 'https://example.com')
        color_modules = request.form.get('color_modules', '#000000')
        color_background = request.form.get('color_background', '#FFFFFF')
        scale = int(request.form.get('scale', 5))  # Lower scale for preview
        border = int(request.form.get('border', 1))
        
        # Create QR code
        qr = segno.make(content, error='h')
        
        # Create a temporary PNG for preview
        output = io.BytesIO()
        qr.save(output, kind='png', dark=color_modules, light=color_background, scale=scale, border=border)
        output.seek(0)
        
        # Encode to base64 for frontend
        img_bytes = output.getvalue()
        img_b64 = base64.b64encode(img_bytes).decode('utf-8')
        
        return jsonify({'preview': 'data:image/png;base64,' + img_b64})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    os.makedirs('templates', exist_ok=True)
    app.run(debug=True, host='0.0.0.0', port=5000)