# QR Code Generator

A simple, open-source QR code generator with customization options. Create beautiful QR codes with custom colors, shapes, logos, and export in multiple formats.

## Features

- Generate QR codes for various content types (URL, text, vCard, email, etc.)
- Customize colors, gradients, and module shapes
- Add logos to QR codes
- Export in PNG, SVG, and PDF formats
- Live preview
- No tracking or complex infrastructure

## Requirements

- Python 3.8+
- pip

## Installation

1. Clone this repository
2. Create a virtual environment:
   ```bash
   python -m venv venv
   ```
3. Activate the virtual environment:
   - On macOS/Linux: `source venv/bin/activate`
   - On Windows: `venv Scripts activate`
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. Run the application:
   ```bash
   python app.py
   ```

## Usage

1. Open your browser and go to `http://localhost:5000`
2. Fill in the form with your content and customization options
3. See the live preview update as you change options
4. Download your QR code in your preferred format

## Technologies Used

- Flask (Python)
- Segno (QR code generation)
- Pillow (image processing)
- Alpine.js (frontend reactivity)
- HTML/CSS

## API Endpoints

- `GET /` - Main interface
- `POST /api/generate` - Generate QR code with provided parameters