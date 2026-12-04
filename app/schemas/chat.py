from pydantic import BaseModel, EmailStr, Field

class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=120)
    message: str = Field(min_length=1, max_length=10000)

class ChatResponse(BaseModel):
    session_id: str
    answer: str
    booking_status: str | None = None
    booking_id: str | None = None

class BookingDetails(BaseModel):
    candidate_name: str | None = None
    email: EmailStr | None = None
    interview_date: str | None = None
    interview_time: str | None = None
    booking_intent: bool = False
