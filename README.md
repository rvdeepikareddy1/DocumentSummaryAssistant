# 📄 Document Summary Assistant

An AI-powered web application that extracts text from PDF documents and images and generates concise, customizable summaries using Google Gemini.

## 🚀 Features

- Upload PDF, PNG, JPG, and JPEG files
- Drag-and-drop document upload
- Extract text from normal PDFs using PyMuPDF
- OCR support for scanned PDFs and images using Tesseract
- AI-powered document summarization using Google Gemini
- Three summary modes:
  - Short
  - Medium
  - Long
- Key-point extraction
- Loading state during processing
- File type validation
- File size validation
- Empty-document handling
- Responsive and user-friendly interface
- Automatic cleanup of temporary uploaded files

## 🛠️ Technology Stack

- Python
- Flask
- PyMuPDF
- Tesseract OCR
- Pytesseract
- Google Gemini API
- HTML
- CSS
- JavaScript
- Gunicorn

## 📁 Project Structure

```text
DocumentSummaryAssistant/
│
├── app.py
├── test_gemini.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── templates/
│   └── index.html
│
└── static/
    ├── style.css
    └── script.js