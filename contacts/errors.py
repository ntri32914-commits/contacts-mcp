class DuplicatePhone(Exception):
    """The phone number already belongs to another contact."""


class NotFound(Exception):
    """The contact does not exist."""


class GroupNotFound(Exception):
    """The group does not exist."""
