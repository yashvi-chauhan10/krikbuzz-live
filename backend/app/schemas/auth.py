import uuid
from pydantic import BaseModel, ConfigDict, EmailStr, Field

class Login(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)

class Signup(Login):
    name: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=8, max_length=128)

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    email: str
    role: str

class Session(BaseModel):
    token: str
    user: UserOut
