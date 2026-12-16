

from fastapi import APIRouter 
from fastapi import HTTPException, status, Depends 
from ..models.user import User

router = APIRouter(prefix='/auth', tags=['/auth'])

@router.post('/register')
def register(db, data: dict) -> User:
    pass 

@router.post('/login')
def login(db, data: dict) -> User:
    pass