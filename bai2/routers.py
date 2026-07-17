from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import Student, Workshop, Registration
from schemas import (
    StudentCreate,
    StudentResponse,
    WorkshopCreate,
    WorkshopResponse
)

router = APIRouter()


@router.post(
    "/students",
    response_model=StudentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_student(
    student: StudentCreate,
    db: Session = Depends(get_db)
):

    code_exists = db.query(Student).filter(
        Student.student_code == student.student_code
    ).first()

    if code_exists:
        raise HTTPException(
            status_code=400,
            detail="Student code already exists"
        )

    email_exists = db.query(Student).filter(
        Student.email == student.email
    ).first()

    if email_exists:
        raise HTTPException(
            status_code=400,
            detail="Email already exists"
        )

    new_student = Student(
        student_code=student.student_code,
        full_name=student.full_name,
        email=student.email,
        status=student.status
    )

    db.add(new_student)
    db.commit()
    db.refresh(new_student)

    return new_student


@router.get(
    "/students",
    response_model=list[StudentResponse]
)
def get_students(
    db: Session = Depends(get_db)
):
    return db.query(Student).all()


@router.post(
    "/workshops",
    response_model=WorkshopResponse,
    status_code=status.HTTP_201_CREATED
)
def create_workshop(
    workshop: WorkshopCreate,
    db: Session = Depends(get_db)
):

    new_workshop = Workshop(
        title=workshop.title,
        description=workshop.description,
        maximum_participants=workshop.maximum_participants,
        status=workshop.status,
        start_time=workshop.start_time
    )

    db.add(new_workshop)
    db.commit()
    db.refresh(new_workshop)

    return new_workshop


@router.get(
    "/workshops",
    response_model=list[WorkshopResponse]
)
def get_workshops(
    db: Session = Depends(get_db)
):
    return db.query(Workshop).all()


@router.get(
    "/workshops/{id}",
    response_model=WorkshopResponse
)
def get_workshop(
    id: int,
    db: Session = Depends(get_db)
):

    workshop = db.query(Workshop).filter(
        Workshop.id == id
    ).first()

    if not workshop:
        raise HTTPException(
            status_code=404,
            detail="Workshop not found"
        )

    return workshop

from sqlalchemy import func
from datetime import datetime
from schemas import (
    RegistrationCreate,
    RegistrationResponse
)




@router.post(
    "/registrations",
    response_model=RegistrationResponse,
    status_code=status.HTTP_201_CREATED
)
def register_workshop(
    request: RegistrationCreate,
    db: Session = Depends(get_db)
):

    # Kiểm tra sinh viên tồn tại
    student = db.query(Student).filter(
        Student.id == request.student_id
    ).first()

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    # Kiểm tra workshop tồn tại
    workshop = db.query(Workshop).filter(
        Workshop.id == request.workshop_id
    ).first()

    if not workshop:
        raise HTTPException(
            status_code=404,
            detail="Workshop not found"
        )

    # Sinh viên phải ACTIVE
    if student.status != "ACTIVE":
        raise HTTPException(
            status_code=400,
            detail="Student is inactive"
        )

    # Workshop phải OPEN
    if workshop.status != "OPEN":
        raise HTTPException(
            status_code=400,
            detail="Workshop is closed"
        )

    # Không được đăng ký trùng
    existed = db.query(Registration).filter(
        Registration.student_id == request.student_id,
        Registration.workshop_id == request.workshop_id,
        Registration.status == "REGISTERED"
    ).first()

    if existed:
        raise HTTPException(
            status_code=400,
            detail="Student already registered"
        )

    # Kiểm tra số lượng đăng ký
    total = db.query(func.count(Registration.id)).filter(
        Registration.workshop_id == request.workshop_id,
        Registration.status == "REGISTERED"
    ).scalar()

    if total >= workshop.maximum_participants:
        raise HTTPException(
            status_code=400,
            detail="Workshop is full"
        )

    registration = Registration(
        student_id=request.student_id,
        workshop_id=request.workshop_id,
        registered_at=datetime.utcnow(),
        status="REGISTERED"
    )

    db.add(registration)
    db.commit()
    db.refresh(registration)

    return registration




@router.get("/students/{id}/workshops")
def get_student_workshops(
    id: int,
    db: Session = Depends(get_db)
):

    student = db.query(Student).filter(
        Student.id == id
    ).first()

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    workshops = (
        db.query(Workshop)
        .join(Registration)
        .filter(
            Registration.student_id == id,
            Registration.status == "REGISTERED"
        )
        .all()
    )

    return {
        "student_id": student.id,
        "full_name": student.full_name,
        "workshops": [
            {
                "id": workshop.id,
                "title": workshop.title
            }
            for workshop in workshops
        ]
    }



@router.get("/workshops/{id}/students")
def get_workshop_students(
    id: int,
    db: Session = Depends(get_db)
):

    workshop = db.query(Workshop).filter(
        Workshop.id == id
    ).first()

    if not workshop:
        raise HTTPException(
            status_code=404,
            detail="Workshop not found"
        )

    students = (
        db.query(Student)
        .join(Registration)
        .filter(
            Registration.workshop_id == id,
            Registration.status == "REGISTERED"
        )
        .all()
    )

    return {
        "workshop_id": workshop.id,
        "title": workshop.title,
        "students": [
            {
                "id": student.id,
                "student_code": student.student_code,
                "full_name": student.full_name
            }
            for student in students
        ]
    }



@router.delete("/registrations/{id}")
def cancel_registration(
    id: int,
    db: Session = Depends(get_db)
):

    registration = db.query(Registration).filter(
        Registration.id == id
    ).first()

    if not registration:
        raise HTTPException(
            status_code=404,
            detail="Registration not found"
        )

    registration.status = "CANCELLED"

    db.commit()

    return {
        "message": "Registration cancelled successfully"
    }