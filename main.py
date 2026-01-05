from typing import Generic, Optional, TypeVar
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel
from datetime import date
from typing import Literal
from schemas import Book, BookCreate, LoanStatus, User, UserCreate
from models import Book as BookModel
from models import User as UserModel
from models import User as UserModel
from models import Loan as LoanModel
from sqlalchemy.orm import Session
from database import get_db
from sqlalchemy.exc import IntegrityError
from fastapi import status
from datetime import datetime, timedelta
from models import Loan as LoanModel
from schemas import Loan, LoanCreate
from models import LoanStatus


T = TypeVar("T")


class APIResponse(BaseModel, Generic[T]):
    status: str
    data: Optional[T] = None
    message: Optional[str] = None


app = FastAPI()


@app.get(
    "/books", response_model=APIResponse[list[Book]], status_code=200
)  # add  with skip/limit pagination).
def books_data(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    data = db.query(BookModel).offset(skip).limit(limit).all()
    return APIResponse(
        status="success", data=data, message="Book details fetched successfully"
    )


@app.get("/books/{book_id}", response_model=APIResponse[Book], status_code=200)
def list_book(book_id: int, db: Session = Depends(get_db)):
    data = db.get(BookModel, book_id)
    if data:
        return APIResponse(
            status="success", data=data, message="Book details fetched successfully"
        )
    raise HTTPException(404, "Book Not Found")


@app.post("/books", response_model=APIResponse[Book], status_code=201)
def add_book(book: BookCreate, db: Session = Depends(get_db)):
    new_book = BookModel(
        title=book.title,
        author=book.author,
        total_copies=book.total_copies,
        isbn=book.isbn,
        publication_year=book.publication_year,
        available_copies=book.total_copies,
    )
    db.add(new_book)
    db.commit()
    db.refresh(new_book)
    return APIResponse(
        status="success", data=new_book, message="Book Added Successfully"
    )


@app.put("/books/{book_id}", response_model=APIResponse[Book], status_code=200)
def update_book(book_id: int, book: BookCreate, db: Session = Depends(get_db)):
    data = db.query(BookModel).get(book_id)
    if data:
        borrow = data.total_copies - data.available_copies
        data.title = book.title
        data.author = book.author
        data.isbn = book.isbn
        data.publication_year = book.publication_year
        data.total_copies = book.total_copies
        data.available_copies = book.total_copies - borrow
        if data.available_copies < 0:
            raise HTTPException(400, "Invalid Count for Total Copies")
        db.commit()
        return APIResponse(
            status="success", data=data, message="Book Updated Successfully"
        )
    raise HTTPException(404, "Book ID  Not Found")


@app.delete("/books/{book_id}", response_model=APIResponse[None], status_code=200)
def delete_book(book_id: int, db: Session = Depends(get_db)):
    data = db.query(BookModel).get(book_id)
    if data:
        db.delete(data)
        db.commit()
        return APIResponse(status="success", message="Book Deleted Successfully")
    raise HTTPException(404, "Book Not Found")


@app.get("/users", response_model=APIResponse[list[User]], status_code=200)
def users_data(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    data = db.query(UserModel).offset(skip).limit(limit).all()
    return APIResponse(
        status="success", data=data, message="User details fetched successfully"
    )


@app.post("/users", response_model=APIResponse[User], status_code=200)
def add_user(user: UserCreate, db: Session = Depends(get_db)):
    new_user = UserModel(name=user.name, email=user.email)
    db.add(new_user)
    try:
        db.commit()
        db.refresh(new_user)
        return APIResponse(
            status="success", data=new_user, message="User Added Successfully"
        )

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
        )


@app.get("/users/{user_id}", response_model=APIResponse[User], status_code=200)
def get_user(user_id: int, db: Session = Depends(get_db)):
    data = db.get(UserModel, user_id)
    if data:
        return APIResponse(
            status="success", data=data, message="Book details fetched successfully"
        )
    raise HTTPException(404, "Book Not Found")


@app.post("/books/{book_id}/borrow", response_model=APIResponse[Loan], status_code=201)
def borrow_book(book_id: int, req: LoanCreate, db: Session = Depends(get_db)):
    with db.begin():
        book = (
            db.query(BookModel)
            .filter(BookModel.id == book_id)
            .with_for_update()
            .first()
        )

        if not book:
            raise HTTPException(404, "Book not found")

        if book.available_copies < 1:
            raise HTTPException(412, "No available copies")

        user = db.query(UserModel).filter(UserModel.id == req.user_id).first()
        if not user:
            raise HTTPException(404, "User not found")

        borrow_date = datetime.utcnow()
        due_date = borrow_date + timedelta(days=14)

        book.available_copies -= 1

        loan = LoanModel(
            book_id=book.id,
            user_id=user.id,
            borrow_date=borrow_date,
            due_date=due_date,
            status=LoanStatus.BORROWED,
        )

        db.add(loan)

        return APIResponse(
            status="success", data=loan, message="Book borrowed successfully"
        )


@app.get("/loans", response_model=APIResponse[list[Loan]], status_code=200)
def get_loans(db:Session=Depends(get_db)):
    data = db.query(LoanModel).all()
    if data:
        return APIResponse(
            status="success", data=data, message="Loan details fetched successfully"
        )
    raise HTTPException(404, message="Loan Not Found")

@app.get("/loans/{loan_id}",response_model=APIResponse[Loan], status_code=200)
def loan_by_id(loan_id:int,db:Session=Depends(get_db)):
    data=db.get(LoanModel,loan_id)
    if data: 
        return APIResponse(
            status="success", data=data, message="Loan details with id fetched successfully"
        )
    raise HTTPException(404, "Loan Not Found")


@app.post("/loans/{loan_id}/return", response_model=APIResponse[Loan], status_code=200)
def return_book(loan_id: int, db: Session = Depends(get_db)):
    with db.begin():

        
        loan = (
            db.query(LoanModel)
            .filter(LoanModel.id == loan_id)
            .with_for_update()
            .first()
        )

        if not loan:
            raise HTTPException(404, "Loan not found")

        if loan.status != "borrowed":
            raise HTTPException(400, "Loan already returned")

       
        book = (
            db.query(BookModel)
            .filter(BookModel.id == loan.book_id)
            .with_for_update()
            .first()
        )

        # 3. Update
        book.available_copies += 1
        loan.status = "returned"
        loan.return_date = datetime.utcnow()

        return APIResponse(
            status="success", data=loan, message="Book returned successfully"
        )
