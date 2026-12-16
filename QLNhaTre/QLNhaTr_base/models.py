from sqlalchemy import Column, Integer, String, DateTime, Enum
from datetime import datetime
from enum import Enum as RoleEnum

from flask_login import UserMixin
from QLNhaTr_base import db


class BaseModel(db.Model):
    __abstract__ = True

    id = Column(Integer, primary_key=True, autoincrement=True)


class UserRoleEnum(RoleEnum):
    ADMIN = 1
    GIAO_VIEN = 2


class User(BaseModel, UserMixin):
    full_name = Column(String(100), nullable=False)
    username = Column(String(50), nullable=False, unique=True)
    password = Column(String(255), nullable=False)

    role = Column(
        Enum(UserRoleEnum),
        default=UserRoleEnum.GIAO_VIEN,
        nullable=False
    )

    created_date = Column(DateTime, default=datetime.now)

    def __str__(self):
        return self.full_name