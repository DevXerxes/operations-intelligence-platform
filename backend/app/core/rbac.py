"""Role definitions and permission checks.

The public prototype collapses full-access roles into MANAGER. Dispatchers get
individual logins so intake uploads retain an accountable audit trail.
"""
from enum import Enum


class Role(str, Enum):
    MANAGER = "manager"
    DISPATCHER = "dispatcher"


# Permission -> roles allowed. Deny by default.
PERMISSIONS: dict[str, set[Role]] = {
    "users.manage": {Role.MANAGER},
    "config.manage": {Role.MANAGER},
    "intake.upload": {Role.MANAGER, Role.DISPATCHER},
    "intake.approve": {Role.MANAGER},
    "schedule.edit": {Role.MANAGER},
    "schedule.view": {Role.MANAGER, Role.DISPATCHER},
    "reports.view": {Role.MANAGER},
    "reports.financial": {Role.MANAGER},
}


def can(role: Role, permission: str) -> bool:
    return role in PERMISSIONS.get(permission, set())
