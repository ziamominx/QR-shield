"""Request bodies and validation rules."""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, Field


class UrlScanRequest(BaseModel):
    url: str = Field(min_length=1, max_length=4096)
    check_redirects: bool = False
    save_history: bool = True


class UrlBatchRequest(BaseModel):
    urls: list[Annotated[str, Field(min_length=1, max_length=4096)]] = Field(min_length=1, max_length=40)


class PayloadScanRequest(BaseModel):
    payload: str = Field(min_length=1, max_length=4096)
    save_history: bool = True


class RedirectRequest(BaseModel):
    url: str = Field(min_length=1, max_length=4096)


class RegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(default="", max_length=80)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class Preferences(BaseModel):
    language: Literal["en", "hi", "mr"] = "en"
    text_size: Literal["normal", "large"] = "normal"
    high_contrast: bool = False
    buddy_animations: bool = True
    voice: bool = False
    notifications: bool = True
