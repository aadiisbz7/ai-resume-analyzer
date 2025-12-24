from flask import Flask, render_template, request, redirect, url_for, session
import pdfplumber
import re

app = Flask(__name__)
app.secret_key = "resume_analyzer_secret"

# =========================
# SKILL MASTER + NORMALIZATION
# =========================
SKILL_SET = {
    "python", "java", "javascript",
    "react", "react.js", "next.js",
    "node", "node.js", "express", "express.js",
    "mongodb", "mysql", "sql",
    "aws", "ec2", "docker", "ci/cd", "github",
    "html", "html5", "css", "css3",
    "machine learning", "data analysis",
    "rest", "restful", "jwt",
    "mern", "cloud", "api", "apis",
    "vercel", "server-side rendering", "ssr"
}

SKILL_NORMALIZATION = {
    "react": "React",
    "react.js": "React",
    "next.js": "Next.js",
    "node": "Node.js",
    "node.js": "Node.js",
    "express": "Express.js",
    "express.js": "Express.js",
    "api": "APIs",
    "apis": "APIs",
    "rest": "APIs",
    "restful": "APIs",
    "html": "HTML",
    "html5": "HTML",
    "css": "CSS",
    "css3": "CSS",
    "ci/cd": "CI/CD",
    "aws": "AWS",
    "ec2": "AWS EC2",
    "mongodb": "MongoDB",
    "mysql": "MySQL",
    "sql": "SQL",
    "github": "GitHub",
    "docker": "Docker",
    "jwt": "JWT",
    "mern": "MERN Stack",
    "vercel": "Vercel",
    "machine learning": "Machine Learning",
    "cloud": "Cloud"
}

# =========================
# FILE TEXT EXTRACTION (PDF + TXT)
# =========================
def extract_text(file):
    if not file or not file.filename:
        return ""

    filename = file.filename.lower()

    try:
        if filename.endswith(".txt"):
            return file.read().decode("utf-8", errors="ignore").lower()

        if filename.endswith(".pdf"):
            text = ""
            with pdfplumber.open(file) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + " "
            return text.lower()
    except:
        return ""

    return ""

# =========================
# SKILL EXTRACTION (MISSING FUNCTION FIX)
# =========================
def extract_skills(text):
    text = re.sub(r"[^a-z0-9.+/ ]", " ", text.lower())
    found = set()
    for raw in SKILL_SET:
        if raw in text:
            found.add(SKILL_NORMALIZATION.get(raw, raw.title()))
    return found

# =========================
# SCORING & FEEDBACK
# =========================
def smart_feedback(match, missing):
    if match >= 80:
        return "Strong ATS match. Resume aligns very well with the job description."
    elif match >= 60:
        return f"Good match. Consider adding experience with {', '.join(list(missing)[:3])}."
    elif match >= 40:
        return f"Moderate match. Resume lacks key skills such as {', '.join(list(missing)[:3])}."
    else:
        return "Low ATS match. Resume needs significant improvement."

def ats_score(resume_text, matched):
    score = min(len(matched) * 5, 50)
    if "project" in resume_text:
        score += 30
    if "experience" in resume_text or "intern" in resume_text:
        score += 20
    return min(score, 100)

def improvement_suggestions(missing, resume_text):
    tips = []
    if missing:
        tips.append("Add experience with: " + ", ".join(list(missing)[:5]))
    if "project" not in resume_text:
        tips.append("Add a Projects section with real-world implementations.")
    if "experience" not in resume_text and "intern" not in resume_text:
        tips.append("Mention internships or professional experience.")
    if not tips:
        tips.append("Resume structure is strong for this role.")
    return tips

def resume_summary(matched, missing):
    text = "Your resume shows strong alignment in "
    text += ", ".join(list(matched)[:5]) + ". "
    if missing:
        text += "To improve further, add hands-on experience with "
        text += ", ".join(list(missing)[:3]) + "."
    return text

# =========================
# LOGIN
# =========================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        session["user"] = request.form["username"]
        return redirect(url_for("index"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))

# =========================
# MAIN PAGE
# =========================
@app.route("/", methods=["GET", "POST"])
def index():
    if "user" not in session:
        return redirect(url_for("login"))

    result = None

    if request.method == "POST":
        resume_text = extract_text(request.files.get("resume"))

        if not resume_text:
            return render_template(
                "index.html",
                user=session["user"],
                result={
                    "score": 0,
                    "ats_score": 0,
                    "matched": [],
                    "missing": [],
                    "summary": "Resume could not be read.",
                    "suggestions": ["Upload a valid PDF or TXT resume."],
                    "feedback": "Invalid resume file."
                }
            )

        jd_text = request.form.get("jd", "").strip().lower()
        jd_file = request.files.get("jd_pdf")
        if jd_file and jd_file.filename:
            jd_text = extract_text(jd_file)

        if not jd_text:
            return render_template(
                "index.html",
                user=session["user"],
                result={
                    "score": 0,
                    "ats_score": 0,
                    "matched": [],
                    "missing": [],
                    "summary": "No Job Description provided.",
                    "suggestions": ["Paste JD or upload JD PDF/TXT."],
                    "feedback": "JD is required."
                }
            )

        jd_skills = extract_skills(jd_text)
        resume_skills = extract_skills(resume_text)

        matched = jd_skills.intersection(resume_skills)
        missing = jd_skills.difference(resume_skills)

        match_percent = round((len(matched) / len(jd_skills)) * 100, 2) if jd_skills else 0

        result = {
            "score": match_percent,
            "ats_score": ats_score(resume_text, matched),
            "matched": sorted(matched),
            "missing": sorted(missing),
            "feedback": smart_feedback(match_percent, missing),
            "suggestions": improvement_suggestions(missing, resume_text),
            "summary": resume_summary(matched, missing)
        }

    return render_template("index.html", result=result, user=session["user"])

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
