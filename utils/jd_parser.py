import re

TECH_KEYWORDS = {
    'Python': ['python', 'django', 'flask', 'fastapi', 'pandas', 'numpy', 'pytest'],
    'JavaScript / TypeScript': ['javascript', 'typescript', 'react', 'next.js', 'vue', 'node.js', 'htmx', 'express'],
    'Databases & SQL': ['postgresql', 'postgres', 'mysql', 'sqlite', 'redis', 'mongodb', 'orm', 'sqlalchemy', 'sql'],
    'System Design & Cloud': ['aws', 'gcp', 'azure', 'docker', 'kubernetes', 'microservices', 'kafka', 'system design', 'rest api', 'graphql', 'ci/cd'],
    'Computer Science Core': ['data structures', 'algorithms', 'object oriented', 'oop', 'concurrency', 'multithreading', 'distributed systems']
}

def parse_job_description(jd_text: str, role_title: str = "Software Engineer"):
    """
    Simulates an LLM API parsing engine.
    Analyzes JD text for key tech stack items, skill requirements, role level,
    generates a personalized study checklist and sample interview prep questions.
    """
    if not jd_text or len(jd_text.strip()) == 0:
        return {
            "error": "Please provide a valid Job Description text to analyze."
        }

    text_lower = jd_text.lower()
    
    # 1. Tech Stack Detection
    detected_tech = []
    for category, keywords in TECH_KEYWORDS.items():
        found = [kw.capitalize() for kw in keywords if re.search(r'\b' + re.escape(kw) + r'\b', text_lower)]
        if found:
            detected_tech.append({
                "category": category,
                "keywords": list(set(found))
            })

    # 2. Extract Key Responsibilities / Sentences containing action verbs
    action_verbs = ['build', 'design', 'develop', 'lead', 'maintain', 'optimize', 'scale', 'collaborate', 'implement', 'manage']
    sentences = re.split(r'[.\n]', jd_text)
    responsibilities = []
    for sentence in sentences:
        clean = sentence.strip()
        if len(clean) > 20 and any(re.search(r'\b' + verb + r'\b', clean.lower()) for verb in action_verbs):
            responsibilities.append(clean[:140] + ('...' if len(clean) > 140 else ''))
        if len(responsibilities) >= 4:
            break
            
    if not responsibilities:
        responsibilities = [
            "Design, build, and maintain efficient, reusable, and reliable code.",
            "Collaborate with cross-functional teams to define, design, and ship new features.",
            "Ensure the best possible performance, quality, and responsiveness of applications."
        ]

    # 3. Dynamic Study Checklist Generation
    checklist = [
        {"task": f"Review core concepts for detected technologies: {', '.join([item for cat in detected_tech for item in cat['keywords'][:3]]) if detected_tech else 'Python & Web Fundamentals'}", "category": "Tech Fundamentals", "status": "Pending"},
        {"task": "Prepare 2 STAR-method stories emphasizing problem-solving and architectural trade-offs.", "category": "Behavioral", "status": "Pending"},
        {"task": f"Practice System Design fundamentals: Data modeling, API endpoints, caching, and scalability for {role_title}.", "category": "System Design", "status": "Pending"},
        {"task": "Prepare insightful questions about team culture, deployment pipeline, and current engineering bottlenecks.", "category": "Questions for Interviewer", "status": "Pending"},
        {"task": "Review past projects on your resume relevant to key requirements in this job description.", "category": "Resume Prep", "status": "Pending"}
    ]

    # 4. Sample Interview Questions Generator
    sample_questions = [
        {"question": "How do you handle database migration and schema updates in a production environment with zero downtime?", "category": "Databases & System Design"},
        {"question": "Describe a time you had to optimize an API endpoint or database query that was suffering from latency.", "category": "Technical & Performance"},
        {"question": "How do you structure microservices or modular web applications for scalability and maintainability?", "category": "System Design"},
        {"question": "Walk me through how you approach test-driven development (TDD) and CI/CD pipelines.", "category": "DevOps & Testing"},
        {"question": "Tell me about a difficult technical disagreement you had with a teammate and how you resolved it.", "category": "Behavioral"}
    ]

    return {
        "role_title": role_title,
        "word_count": len(jd_text.split()),
        "detected_tech": detected_tech,
        "key_responsibilities": responsibilities,
        "study_checklist": checklist,
        "sample_questions": sample_questions
    }
