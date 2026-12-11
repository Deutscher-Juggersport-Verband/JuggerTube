from pydantic import StrictBool

from .common import InputModel, Name


class ApiKeyInput(InputModel):
    name: Name


class AutoApproveInput(InputModel):
    auto_approve: StrictBool
