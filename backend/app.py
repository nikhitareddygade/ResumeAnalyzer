# backend/app.py

from flask import Flask, request, jsonify
import os
import tempfile
from werkzeug.utils import secure_filename
from utils.text_processing import extract_text, analyze_resume

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = tempfile.gettempdir()

ALLOWED_EXTENSIONS = {'pdf', 'docx', 'txt'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/analyze', methods=['POST'])
def analyze():
    if 'resume' not in request.files or 'job_description' not in request.files:
        return jsonify({'error': 'Missing resume or job description file'}), 400

    resume_file = request.files['resume']
    jd_file = request.files['job_description']

    if not allowed_file(resume_file.filename) or not allowed_file(jd_file.filename):
        return jsonify({'error': 'Unsupported file type'}), 400

    resume_path = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(resume_file.filename))
    jd_path = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(jd_file.filename))

    resume_file.save(resume_path)
    jd_file.save(jd_path)

    resume_text = extract_text(resume_path)
    jd_text = extract_text(jd_path)

    result = analyze_resume(resume_text, jd_text)
    return jsonify(result)

if __name__ == '__main__':
    app.run(debug=True)


# backend/utils/text_processing.py

import re
from collections import Counter
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from docx import Document
from pdfminer.high_level import extract_text as extract_pdf_text

# Helper: extract text from PDF/DOCX/TXT

def extract_text(filepath):
    if filepath.endswith('.pdf'):
        return extract_pdf_text(filepath)
    elif filepath.endswith('.docx'):
        return extract_text_from_docx(filepath)
    elif filepath.endswith('.txt'):
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    else:
        return ""

def extract_text_from_docx(path):
    doc = Document(path)
    return '\n'.join([para.text for para in doc.paragraphs])

# Helper: extract keywords

def extract_keywords(text):
    words = re.findall(r'\b\w{2,}\b', text.lower())
    keywords = [w for w in words if w not in ENGLISH_STOP_WORDS and not w.isdigit()]
    return set(keywords)

# Helper: split resume into sections

def extract_sections(text):
    sections = {
        "summary": "",
        "skills": "",
        "experience": "",
        "education": ""
    }
    current = None
    for line in text.split('\n'):
        line_lower = line.lower().strip()
        if 'summary' in line_lower:
            current = 'summary'
        elif 'skill' in line_lower:
            current = 'skills'
        elif 'experience' in line_lower:
            current = 'experience'
        elif 'education' in line_lower:
            current = 'education'
        if current:
            sections[current] += line.strip() + ' '
    return sections

# Core: analyze resume and JD

def analyze_resume(resume_text, jd_text):
    resume_keywords = extract_keywords(resume_text)
    jd_keywords = extract_keywords(jd_text)

    missing_keywords = list(jd_keywords - resume_keywords)
    matched_keywords = list(resume_keywords & jd_keywords)

    resume_sections = extract_sections(resume_text)
    suggestions = {}

    # Summary suggestions
    if len(resume_sections['summary'].split()) > 60:
        suggestions['summary'] = "Consider shortening the summary to improve clarity."

    # Skills suggestions
    if 'skills' not in resume_sections or not resume_sections['skills'].strip():
        suggestions['skills'] = "Add a Skills section to list relevant tools and technologies."
    else:
        suggestions['skills'] = f"You are missing these important keywords: {', '.join(missing_keywords[:10])}"

    # Experience suggestions
    if 'experience' not in resume_sections or not resume_sections['experience'].strip():
        suggestions['experience'] = "Include your work experience and responsibilities aligned with the job role."
    elif len(resume_sections['experience'].split()) < 100:
        suggestions['experience'] = "Add more context or quantifiable achievements to your experience."

    # Education suggestions
    if 'education' not in resume_sections or not resume_sections['education'].strip():
        suggestions['education'] = "Add an Education section with relevant degrees/certifications."

    return {
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords[:20],
        "section_suggestions": suggestions
    }
