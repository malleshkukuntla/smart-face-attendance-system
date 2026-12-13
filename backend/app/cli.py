import click
from datetime import date, timedelta

from .extensions import db
from .models import (AcademicYear, Admin, ClassRoom, Department, Enrollment, Faculty, FacultyAssignment, FaceEmbedding,
                     Holiday, Semester, Student, Subject, User, utcnow)
from .utils.helpers import EMAIL_RE, validate_password, get_int


def register_cli(app):
    @app.cli.command("init-db")
    def init_db():
        """Create all tables (safe to run repeatedly)."""
        db.create_all()
        click.echo("Database tables ready.")

    @app.cli.command("create-admin")
    @click.option("--email", prompt=True)
    @click.option("--name", prompt="Full name")
    @click.password_option()
    def create_admin(email, name, password):
        """Create the initial administrator (password is prompted, never stored in files)."""
        email = email.strip().lower()
        if not EMAIL_RE.match(email):
            raise click.ClickException("Invalid email")
        err = validate_password(password)
        if err:
            raise click.ClickException(err)
        if User.query.filter_by(email=email).first():
            raise click.ClickException("A user with this email already exists")
        u = User(email=email, full_name=name.strip(), role="admin", is_active=True, email_verified=True)
        u.set_password(password)
        db.session.add(u)
        db.session.flush()
        db.session.add(Admin(user_id=u.id))
        db.session.commit()
        click.echo(f"Admin created: {email}")

    @app.cli.command("seed-sample")
    @click.password_option(prompt="Password for ALL sample accounts")
    def seed_sample(password):
        """Optional DEMO data. All sample accounts use @sample.local emails and a [SAMPLE] name prefix."""
        err = validate_password(password)
        if err:
            raise click.ClickException(err)
        if Department.query.filter_by(code="CSE").first():
            raise click.ClickException("Sample data seems to exist already")
        today = date.today()
        year = AcademicYear(name=f"{today.year}-{str(today.year + 1)[2:]}", start_date=date(today.year, 6, 1),
                            end_date=date(today.year + 1, 5, 31), is_current=True)
        cse, ece = Department(name="Computer Science", code="CSE"), Department(name="Electronics", code="ECE")
        db.session.add_all([year, cse, ece])
        db.session.flush()
        db.session.add(Semester(name="Semester 1", academic_year_id=year.id, start_date=date(today.year, 6, 1), end_date=date(today.year, 11, 30)))
        db.session.add(Semester(name="Semester 2", academic_year_id=year.id, start_date=date(today.year, 12, 1), end_date=date(today.year + 1, 5, 31)))
        cls = ClassRoom(name="CSE-A", department_id=cse.id, academic_year_id=year.id)
        db.session.add(cls)
        subs = [Subject(code="CS101", name="Data Structures", department_id=cse.id),
                Subject(code="CS102", name="Database Systems", department_id=cse.id)]
        db.session.add_all(subs)
        db.session.flush()
        facs = []
        for i in (1, 2):
            u = User(email=f"sample.faculty{i}@sample.local", full_name=f"[SAMPLE] Faculty {i}", role="faculty", email_verified=True)
            u.set_password(password)
            db.session.add(u)
            db.session.flush()
            f = Faculty(user_id=u.id, employee_id=f"SAMPLE-F{i}", department_id=cse.id)
            db.session.add(f)
            facs.append(f)
        db.session.flush()
        for f, s in zip(facs, subs):
            db.session.add(FacultyAssignment(faculty_id=f.id, class_id=cls.id, subject_id=s.id))
        for i in range(1, 6):
            u = User(email=f"sample.student{i}@sample.local", full_name=f"[SAMPLE] Student {i}", phone=f"90000000{i:02d}", role="student", email_verified=True)
            u.set_password(password)
            db.session.add(u)
            db.session.flush()
            st = Student(user_id=u.id, roll_number=f"SAMPLE{i:03d}", department_id=cse.id, academic_year_id=year.id, class_id=cls.id)
            db.session.add(st)
            db.session.flush()
            db.session.add(Enrollment(student_id=st.id, class_id=cls.id, academic_year_id=year.id))
        db.session.add(Holiday(date=today + timedelta(days=14), name="[SAMPLE] Founders Day", kind="holiday"))
        db.session.commit()
        click.echo("Sample data created: faculty sample.faculty1/2@sample.local, students sample.student1..5@sample.local")

    @app.cli.command("purge-faces")
    def purge_faces():
        """Delete face data older than the configured retention period."""
        from datetime import timedelta as td
        n = FaceEmbedding.query.filter(FaceEmbedding.enrolled_at < utcnow() - td(days=get_int("face_retention_days"))).delete()
        db.session.commit()
        click.echo(f"Deleted {n} expired embeddings.")
