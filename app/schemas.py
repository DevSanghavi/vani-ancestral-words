"""Pydantic request/response models for the VANI API."""
from pydantic import BaseModel, Field
from typing import Optional


# ------------------------------------------------------------------ users
class RegisterIn(BaseModel):
    username: str = Field(..., min_length=3, max_length=30)
    password: str = Field(..., min_length=6, max_length=128)
    display_name: Optional[str] = Field(None, max_length=60)
    bio: Optional[str] = Field(None, max_length=300)
    kind: Optional[str] = Field(None, max_length=20)


class LoginIn(BaseModel):
    username: str
    password: str


class UpdateMe(BaseModel):
    display_name: Optional[str] = Field(None, max_length=60)
    bio: Optional[str] = Field(None, max_length=300)
    script: Optional[str] = Field(None, max_length=30)
    supporter: Optional[str] = Field(None, max_length=20)


class FollowersOut(BaseModel):
    followers: int
    following: int


# ------------------------------------------------------------------ words
class WordCreate(BaseModel):
    native_word: str = Field(..., min_length=1, max_length=80)
    transliteration: str = Field(..., min_length=1, max_length=180)
    meaning_english: str = Field(..., min_length=1, max_length=400)
    native_script: str = Field(default="", max_length=200)
    meaning_native: str = Field(default="", max_length=400)
    origin_note: str = Field(default="", max_length=400)
    usage_context: str = Field(default="", max_length=200)
    language: str = Field(default="", max_length=60)
    region: str = Field(default="", max_length=80)
    tags: str = Field(default="", max_length=240)
    script: str = Field(default="latin", max_length=30)


class VoteIn(BaseModel):
    value: int = Field(..., ge=-1, le=1)