from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

Category = Literal["Pricing","Booking","Rescheduling","Cancellation","Complaint","Payment","Service information","Follow-up","Multiple requests","Ambiguous","Spam"]
Priority = Literal["low","normal","high","urgent"]
Sentiment = Literal["positive","neutral","negative","frustrated","angry","unclear"]


class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)


class Request(Strict):
    email_id:str=Field(pattern=r"^M[0-9]{4}$")
    version:int=Field(ge=1)
    confirm_live:bool=False
    replace_draft:bool=False


class Facts(Strict):
    customer_name:str|None
    email:str|None
    phone:str|None
    service_type:str|None
    property_type:str|None
    bedrooms:int|None
    bathrooms:float|None
    property_size:str|None
    requested_date:str|None
    preferred_time:str|None
    zip_code:str|None
    service_address:str|None
    booking_reference:str|None
    additional_requirements:str|None
    budget:str|None
    area:str|None


class Analysis(Strict):
    classification:Category
    primary_intent:str
    secondary_intents:list[Category]
    sentiment:Sentiment
    priority:Priority
    explanation:str
    extracted_fields:Facts
    missing_fields:list[str]
    uncertainty_reasons:list[str]
    escalation_required:bool
    escalation_reason:str|None
    recommended_action:str


class Plan(Analysis):
    greeting:Literal["Hi","Hello","Dear"]
    acknowledgment:Literal["Thanks for reaching out!","Thank you for contacting us.","Thanks for your message!"]
    question:Literal["scope","size","date","reference","details","none"]


class Result(Analysis):
    resolved_date:str|None
    response_subject:str|None
    response_body:str|None
    review_required:bool
