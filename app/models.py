"""Request and response shapes. Pydantic validates everything that comes in and goes out."""
from typing import Literal

from pydantic import BaseModel, Field

Category = Literal[
    "viewing_request",
    "maintenance",
    "valuation",
    "tenancy_question",
    "landlord_enquiry",
    "complaint",
    "other",
]
Urgency = Literal["low", "medium", "high"]
Source = Literal["website", "email", "rightmove", "zoopla", "onthemarket", "sms", "other"]


class Enquiry(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000, description="The enquiry exactly as it arrived.")
    source: Source = "website"
    sender_name: str | None = Field(None, max_length=120)
    sender_email: str | None = Field(None, max_length=200)


class Contact(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None


class Triage(BaseModel):
    category: Category
    urgency: Urgency
    needs_human: bool = Field(description="True when a person should handle it: complaints, money, legal, or anything unclear.")
    summary: str = Field(max_length=200, description="One line a busy agent can read in two seconds.")
    contact: Contact = Contact()
    property_reference: str | None = Field(None, description="Address, postcode or listing reference if mentioned.")
    requested_times: list[str] = Field(default_factory=list, description="Viewing or visit times the sender asked for, as written.")
    reply_draft: str = Field(description="A short, friendly reply for the agent to check and send.")
    confidence: float = Field(ge=0, le=1)
    engine: str = Field("", description="Which triager produced this (llm model name or 'rules').")
