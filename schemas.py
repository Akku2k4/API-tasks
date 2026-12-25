from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    title: str
    done: bool = False

class UserCreate(BaseModel):
    username: str
    password: str = Field(min_length=8)