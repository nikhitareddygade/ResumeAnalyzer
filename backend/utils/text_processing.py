# backend/utils/text_processing.py

import re
from collections import Counter
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from docx import Document
from pdfminer.high_level import extract_text as extract_pdf_text

TECHNICAL_KEYWORDS = {
    "java", "python", "javascript", "html", "css", "sql", "mysql", "mongodb",
    "oracle", "mssql", "nodejs", "expressjs", "react", "angularjs", "json",
    "rest", "restful", "xml", "docker", "airflow", "splunk", "hadoop", "spark",
    "r", "nosql", "git", "github", "j2ee", "go", "golang", "kubernetes",
    "linux", "unix", "bash", "shell", "elasticsearch", "bootstrap"
}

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

# Improved: extract only technical keywords (case-insensitive)

def extract_keywords(text):
    words = re.findall(r'\b[a-zA-Z][a-zA-Z0-9\+\#\.]{2,}\b', text.lower())
    tech_keywords_lower = {kw.lower() for kw in TECHNICAL_KEYWORDS}
    return {w for w in words if w in tech_keywords_lower}

# Helper: split resume into sections (improved matching)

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

        if any(keyword in line_lower for keyword in ['summary']):
            current = 'summary'
        elif any(keyword in line_lower for keyword in ['skill', 'technologies', 'languages', 'tools']):
            current = 'skills'
        elif any(keyword in line_lower for keyword in ['experience', 'projects']):
            current = 'experience'
        elif any(keyword in line_lower for keyword in ['education', 'degree']):
            current = 'education'

        if current:
            sections[current] += line.strip() + ' '
    return sections

# Helper: extract relevant JD skills/qualifications section

def extract_relevant_jd_section(jd_text):
    jd_lines = jd_text.lower().split('\n')
    target_sections = ['qualifications', 'skills', 'requirements']
    capturing = False
    section_text = ""

    for line in jd_lines:
        if any(title in line for title in target_sections):
            capturing = True
            continue
        if capturing:
            if line.strip() == "" or any(header in line for header in ['responsibilities', 'about', 'summary']):
                break
            section_text += line.strip() + ' '

    return section_text if section_text else jd_text  # fallback to full JD

# Core: analyze resume and JD

def analyze_resume(resume_text, jd_text):
    resume_sections = extract_sections(resume_text)

    resume_skills_text = resume_sections.get('skills', '')
    jd_relevant_section = extract_relevant_jd_section(jd_text)

    print("Resume skills text:", resume_skills_text)
    print("JD relevant section:", jd_relevant_section)

    resume_keywords = extract_keywords(resume_skills_text)
    jd_keywords = extract_keywords(jd_relevant_section)

    print("Resume keywords:", resume_keywords)
    print("JD keywords:", jd_keywords)

    missing_keywords = sorted(list(jd_keywords - resume_keywords))
    matched_keywords = sorted(list(resume_keywords & jd_keywords))

    suggestions = {}

    if not resume_skills_text.strip():
        suggestions['skills'] = "Add a Skills section to list relevant tools and technologies."
    else:
        suggestions['skills'] = f"You are missing these important skills/keywords: {', '.join(missing_keywords[:10])}"

    return {
        "matched_keywords": matched_keywords[:20],
        "missing_keywords": missing_keywords[:20],
        "section_suggestions": suggestions
    }