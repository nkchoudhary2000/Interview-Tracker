from datetime import datetime, date, timedelta
from app import create_app
from models import db, Company, JobRole, Round, Interviewer, QuestionAnswer, ResumeVersion, CompensationModel
from utils.comp_calculator import calculate_compensation

app = create_app('dev')

def seed_database():
    with app.app_context():
        # Clear existing
        db.drop_all()
        db.create_all()

        print("Seeding sample data...")

        # 1. Create Companies
        stripe = Company(name="Stripe", website="https://stripe.com", location="San Francisco, CA", notes="Payments infrastructure leader.")
        google = Company(name="Google", website="https://careers.google.com", location="Mountain View, CA", notes="Cloud and Distributed Systems division.")
        openai = Company(name="OpenAI", website="https://openai.com", location="San Francisco, CA", notes="AI Research and Infrastructure team.")
        anthropic = Company(name="Anthropic", website="https://anthropic.com", location="San Francisco, CA", notes="AI Safety & Systems engineering.")

        db.session.add_all([stripe, google, openai, anthropic])
        db.session.flush()

        # 2. Create Job Roles
        role_stripe = JobRole(
            company_id=stripe.id,
            title="Staff Full Stack Engineer",
            location="San Francisco, CA",
            work_location_type="Hybrid",
            salary_min=180000.0,
            salary_max=220000.0,
            status="Interviewing",
            job_description="Architect scalable APIs, high-throughput microservices, and slick developer tools using Python, Flask, TypeScript, and PostgreSQL.",
            applied_date=date.today() - timedelta(days=20)
        )

        role_google = JobRole(
            company_id=google.id,
            title="Senior Software Engineer - Cloud",
            location="Remote",
            work_location_type="Remote",
            salary_min=190000.0,
            salary_max=240000.0,
            status="Offered",
            job_description="Build distributed storage services and low-latency cloud infrastructure.",
            applied_date=date.today() - timedelta(days=35)
        )

        role_openai = JobRole(
            company_id=openai.id,
            title="Backend Systems Engineer",
            location="San Francisco, CA",
            work_location_type="Onsite",
            salary_min=200000.0,
            salary_max=250000.0,
            status="Applied",
            job_description="Scale high-concurrency model inference pipelines.",
            applied_date=date.today() - timedelta(days=5)
        )

        role_anthropic = JobRole(
            company_id=anthropic.id,
            title="Infrastructure Lead",
            location="Remote",
            work_location_type="Remote",
            salary_min=210000.0,
            salary_max=260000.0,
            status="Wishlist",
            job_description="Lead core cluster orchestration and observability tooling.",
            applied_date=date.today()
        )

        db.session.add_all([role_stripe, role_google, role_openai, role_anthropic])
        db.session.flush()

        # 3. Create Rounds & Interviewers for Stripe
        r1_stripe = Round(
            job_role_id=role_stripe.id,
            round_number=1,
            name="Recruiter Screen",
            scheduled_at=datetime.utcnow() - timedelta(days=15),
            status="Passed",
            notes="Great overview of team roadmap and tech stack."
        )

        r2_stripe = Round(
            job_role_id=role_stripe.id,
            round_number=2,
            name="Technical Interview",
            scheduled_at=datetime.utcnow() - timedelta(days=8),
            status="Passed",
            notes="Live coding session on caching strategies and rate limiters.",
            follow_up_date=date.today() - timedelta(days=1),
            is_followed_up=False # Overdue alert test!
        )

        r3_stripe = Round(
            job_role_id=role_stripe.id,
            round_number=3,
            name="System Design",
            scheduled_at=datetime.utcnow() + timedelta(days=2),
            status="Scheduled",
            notes="Prepare data modeling for global transaction processing ledger.",
            follow_up_date=date.today() + timedelta(days=3)
        )

        db.session.add_all([r1_stripe, r2_stripe, r3_stripe])
        db.session.flush()

        # Interviewers
        i1 = Interviewer(round_id=r1_stripe.id, name="Sarah Jenkins", role="Lead Talent Recruiter", email="sjenkins@stripe.com")
        i2 = Interviewer(round_id=r2_stripe.id, name="David Chen", role="Staff Engineer", linkedin_url="https://linkedin.com/in/davidchen")
        i3 = Interviewer(round_id=r3_stripe.id, name="Alex Rivera", role="Engineering Manager", email="arivera@stripe.com")

        db.session.add_all([i1, i2, i3])

        # Q&A for Stripe r2
        qa1 = QuestionAnswer(
            round_id=r2_stripe.id,
            question="How do you implement distributed rate limiting with Redis?",
            answer="Used a sliding window log algorithm with Redis sorted sets to track timestamped request tokens.",
            category="Technical",
            rating=5,
            notes="Interviewer was impressed with boundary condition handling."
        )
        qa2 = QuestionAnswer(
            round_id=r2_stripe.id,
            question="Describe a time you had to refactor a legacy database schema with zero downtime.",
            answer="Detailed dual-write pattern during shadow deployment and backward compatible migrations.",
            category="System Design",
            rating=4,
            notes="Good trade-off analysis on schema lock contention."
        )

        db.session.add_all([qa1, qa2])

        # 4. Compensation Model for Google Offer
        comp = calculate_compensation(base_salary=210000, annual_bonus_pct=15, equity_total_val=200000, equity_vesting_years=4, sign_on_bonus=30000)
        comp_google = CompensationModel(
            job_role_id=role_google.id,
            base_salary=210000,
            annual_bonus_pct=15,
            equity_total_val=200000,
            equity_vesting_years=4,
            sign_on_bonus=30000,
            calculated_tc=comp['first_year_tc'],
            notes="Formal offer letter received."
        )
        db.session.add(comp_google)

        # 5. Resume Versions
        res1 = ResumeVersion(title="FullStack Lead Resume 2026", version_tag="v1.0-FullStack", notes="Optimized for Flask, React, and Python roles.")
        res2 = ResumeVersion(title="Backend Systems & Cloud Resume", version_tag="v2.1-Backend", notes="Emphasizes PostgreSQL performance and Kubernetes.")
        db.session.add_all([res1, res2])

        db.session.commit()
        print("Database successfully seeded with realistic sample data!")

if __name__ == '__main__':
    seed_database()
