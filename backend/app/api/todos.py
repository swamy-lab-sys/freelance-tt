"""
Todos API - Task management endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.todo import Todo
from app.schemas.todo import TodoCreate, TodoUpdate, TodoResponse

router = APIRouter()


@router.get("/", response_model=List[TodoResponse])
async def get_todos(
    status: Optional[str] = Query(None, regex="^(pending|in_progress|completed)$"),
    priority: Optional[str] = Query(None, regex="^(low|medium|high|critical)$"),
    project_id: Optional[int] = None,
    include_archived: bool = False,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's todos with filters and pagination"""
    query = db.query(Todo).filter(Todo.user_id == current_user.id)

    if not include_archived:
        query = query.filter(Todo.is_archived == False)

    if status:
        query = query.filter(Todo.status == status)

    if priority:
        query = query.filter(Todo.priority == priority)

    if project_id:
        query = query.filter(Todo.project_id == project_id)

    # Order: Critical > High > Medium > Low, then by due_date
    priority_order = {
        'critical': 4,
        'high': 3,
        'medium': 2,
        'low': 1
    }

    # Custom sort by priority
    todos = query.all()
    todos.sort(key=lambda t: (
        -priority_order.get(t.priority, 0),
        t.due_date if t.due_date else datetime.max,
        -t.created_at.timestamp()
    ))

    offset = (page - 1) * limit
    return todos[offset:offset + limit]


@router.post("/", response_model=TodoResponse, status_code=201)
async def create_todo(
    todo_data: TodoCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create new todo"""
    todo = Todo(
        user_id=current_user.id,
        **todo_data.dict()
    )
    db.add(todo)
    db.commit()
    db.refresh(todo)
    return todo


@router.get("/{todo_id}", response_model=TodoResponse)
async def get_todo(
    todo_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific todo"""
    todo = db.query(Todo).filter(
        Todo.id == todo_id,
        Todo.user_id == current_user.id
    ).first()

    if not todo:
        raise HTTPException(404, "Todo not found")

    return todo


@router.patch("/{todo_id}", response_model=TodoResponse)
async def update_todo(
    todo_id: int,
    todo_update: TodoUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update todo"""
    todo = db.query(Todo).filter(
        Todo.id == todo_id,
        Todo.user_id == current_user.id
    ).first()

    if not todo:
        raise HTTPException(404, "Todo not found")

    update_data = todo_update.dict(exclude_unset=True)

    # Auto-set completed_at when status changes to completed
    if update_data.get('status') == 'completed' and todo.status != 'completed':
        update_data['completed_at'] = datetime.utcnow()
    elif update_data.get('status') != 'completed' and todo.status == 'completed':
        update_data['completed_at'] = None

    for field, value in update_data.items():
        setattr(todo, field, value)

    db.commit()
    db.refresh(todo)
    return todo


@router.post("/{todo_id}/toggle", response_model=TodoResponse)
async def toggle_todo(
    todo_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Quick toggle: pending <-> completed"""
    todo = db.query(Todo).filter(
        Todo.id == todo_id,
        Todo.user_id == current_user.id
    ).first()

    if not todo:
        raise HTTPException(404, "Todo not found")

    if todo.status == 'completed':
        todo.status = 'pending'
        todo.completed_at = None
    else:
        todo.status = 'completed'
        todo.completed_at = datetime.utcnow()

    db.commit()
    db.refresh(todo)
    return todo


@router.post("/{todo_id}/archive")
async def archive_todo(
    todo_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Archive completed todo"""
    todo = db.query(Todo).filter(
        Todo.id == todo_id,
        Todo.user_id == current_user.id
    ).first()

    if not todo:
        raise HTTPException(404, "Todo not found")

    if todo.status != 'completed':
        raise HTTPException(400, "Only completed todos can be archived")

    todo.is_archived = True
    todo.archived_at = datetime.utcnow()
    db.commit()

    return {"message": "Todo archived successfully"}


@router.delete("/{todo_id}")
async def delete_todo(
    todo_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete todo"""
    todo = db.query(Todo).filter(
        Todo.id == todo_id,
        Todo.user_id == current_user.id
    ).first()

    if not todo:
        raise HTTPException(404, "Todo not found")

    db.delete(todo)
    db.commit()

    return {"message": "Todo deleted successfully"}
