from typing import Literal
from pydantic import BaseModel
from datetime import datetime

from enum import Enum


class LoanStatus(str, Enum):
    borrowed = "borrowed"
    returned = "returned"
    overdue = "overdue"


# Book Class
class BookBase(BaseModel):
    title: str
    author: str
    isbn: str
    publication_year: int
    total_copies: int


class BookCreate(BookBase):
    pass


class Book(BookBase):
    id: int
    available_copies: int

    class Config:
        from_attributes = True


# Userclass
class UserBase(BaseModel):
    name: str
    email: str


class UserCreate(UserBase):
    pass


class User(UserBase):
    id: int

    class Config:
        from_attributes = True


# Loan Class
class LoanBase(BaseModel):
    book_id: int
    user_id: int
    borrow_date: datetime
    due_date: datetime
    return_date: datetime | None
    status: LoanStatus


class LoanCreate(BaseModel):
    
    user_id: int


class Loan(LoanBase):
    id: int

    class Config:
        from_attributes = True
