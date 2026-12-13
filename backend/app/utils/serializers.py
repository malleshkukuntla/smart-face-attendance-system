from ..models import ClassRoom, Student


def serialize_user(u):
    d = {"id": u.id, "email": u.email, "role": u.role, "full_name": u.full_name, "phone": u.phone,
         "is_active": u.is_active, "email_verified": u.email_verified,
         "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
         "created_at": u.created_at.isoformat()}
    if u.role == "student" and u.student:
        s = u.student
        d.update(student_id=s.id, roll_number=s.roll_number, department_id=s.department_id,
                 department=s.department.name if s.department else None, academic_year_id=s.academic_year_id,
                 class_id=s.class_id, class_name=s.classroom.name if s.classroom else None)
    if u.role == "faculty" and u.faculty:
        f = u.faculty
        d.update(faculty_id=f.id, employee_id=f.employee_id, department_id=f.department_id,
                 department=f.department.name if f.department else None)
    return d


def serialize_student(s):
    return {"id": s.id, "user_id": s.user_id, "full_name": s.user.full_name, "email": s.user.email,
            "phone": s.user.phone, "is_active": s.user.is_active, "roll_number": s.roll_number,
            "department_id": s.department_id, "department": s.department.name if s.department else None,
            "academic_year_id": s.academic_year_id, "class_id": s.class_id,
            "class_name": s.classroom.name if s.classroom else None,
            "registered_at": s.registered_at.isoformat()}


def serialize_faculty(f):
    return {"id": f.id, "user_id": f.user_id, "full_name": f.user.full_name, "email": f.user.email,
            "phone": f.user.phone, "is_active": f.user.is_active, "employee_id": f.employee_id,
            "department_id": f.department_id, "department": f.department.name if f.department else None}


def serialize_class(c):
    d = c.to_dict()
    d["department"] = c.department.name if c.department else None
    d["academic_year"] = c.academic_year.name if c.academic_year else None
    return d


def serialize_subject(s):
    d = s.to_dict()
    d["department"] = s.department.name if s.department else None
    return d


def serialize_assignment(a):
    d = a.to_dict()
    d.update(faculty_name=a.faculty.user.full_name, class_name=a.classroom.name, subject_name=a.subject.name,
             subject_code=a.subject.code)
    return d


def serialize_timetable(t):
    from ..extensions import db
    from ..models import Faculty, Subject
    d = t.to_dict()
    c, s, f = db.session.get(ClassRoom, t.class_id), db.session.get(Subject, t.subject_id), db.session.get(Faculty, t.faculty_id)
    d.update(class_name=c.name if c else None, subject_name=s.name if s else None,
             faculty_name=f.user.full_name if f else None)
    return d


def serialize_session(s):
    d = s.to_dict()
    d.update(class_name=s.classroom.name, subject_name=s.subject.name, faculty_name=s.faculty.user.full_name)
    return d


def serialize_attendance(a):
    d = a.to_dict()
    st, se = a.student, a.session
    d.update(student_name=st.user.full_name, roll_number=st.roll_number, session_date=se.session_date.isoformat(),
             subject_name=se.subject.name, class_name=se.classroom.name, class_id=se.class_id,
             subject_id=se.subject_id, faculty_id=se.faculty_id)
    return d


def serialize_leave(l):
    d = l.to_dict()
    d.update(student_name=l.student.user.full_name, roll_number=l.student.roll_number,
             class_name=l.student.classroom.name if l.student.classroom else None)
    return d
