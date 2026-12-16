from sqlalchemy.orm import Session
from app.database import get_db
from app.common.response import Response
from fastapi import APIRouter, Query, Depends
from app.dependencies.auth import get_current_admin
from app.models.user import User
from app.schemas.course import CourseCreateRequest, CourseUpdateRequest
from app.services import course_sevrice

router = APIRouter(prefix="/courses", tags=["课程相关的API接口"])


@router.get("")
def list_courses(
    keywords: str | None = Query(
        default=None, description="按名称，编码，简介模糊查询"
    ),
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    data = course_sevrice.list_courses(db, keywords)
    return Response.success(data=data)


@router.post("")
def create_course(
    data: CourseCreateRequest,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    course = course_sevrice.create_course(db, data)
    return Response.success(data=course)


@router.put("/{course_id}")
def update_course(
    course_id: int,
    data: CourseUpdateRequest,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    course = course_sevrice.update_course(db, course_id, data)
    return Response.success(data=course)


@router.delete("/{course_id}")
def delete_course(
    course_id: int,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    course_sevrice.delete_course(db, course_id)
    return Response.success()
