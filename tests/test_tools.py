from utils.comp_calculator import calculate_compensation
from utils.jd_parser import parse_job_description

def test_compensation_calculator_math():
    res = calculate_compensation(
        base_salary=150000,
        annual_bonus_pct=20,
        equity_total_val=100000,
        equity_vesting_years=4,
        sign_on_bonus=10000
    )

    assert res['base_salary'] == 150000.0
    assert res['annual_bonus_amount'] == 30000.0 # 20% of 150k
    assert res['annual_equity_amount'] == 25000.0 # 100k / 4
    assert res['first_year_tc'] == 215000.0 # 150k + 30k + 25k + 10k
    assert res['recurring_annual_tc'] == 205000.0 # 150k + 30k + 25k

def test_llm_jd_parser():
    sample_jd = """
    We are looking for a Senior Python Developer to build high-concurrency microservices.
    Requirements:
    - 5+ years experience with Python, Flask, and PostgreSQL.
    - Strong understanding of System Design, Docker, and REST APIs.
    - Design and build robust web applications and automated unit testing with pytest.
    """
    
    parsed = parse_job_description(sample_jd, "Senior Python Developer")
    assert parsed['role_title'] == "Senior Python Developer"
    assert len(parsed['detected_tech']) > 0
    assert len(parsed['study_checklist']) == 5
    assert len(parsed['sample_questions']) == 5

def test_resume_version_endpoint(client, app):
    client.post('/tools/resume/add', data={
        'title': 'Cloud Architect Resume',
        'version_tag': 'v3.0',
        'file_path_or_url': 'https://drive.google.com/test'
    })

    headers = {'HX-Request': 'true'}
    res = client.get('/tools', headers=headers)
    assert b"Cloud Architect Resume" in res.data
