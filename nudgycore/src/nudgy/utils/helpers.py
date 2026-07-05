from typing import TypeVar

T = TypeVar("T")


def clamp(value: T, lower: T, upper: T) -> T:
    """Clamp a value between a lower and upper bound.

    Returns ``lower`` if ``value`` is less than ``lower``,
    ``upper`` if ``value`` is greater than ``upper``,
    and ``value`` itself otherwise.

    Args:
        value: The value to clamp.
        lower: The minimum allowed value.
        upper: The maximum allowed value.

    Returns:
        The value constrained to the range ``[lower, upper]``.

    Raises:
        ValueError: If ``lower`` is greater than ``upper``.

    Example:
        >>> clamp(5, 0, 10)
        5
        >>> clamp(-3, 0, 10)
        0
        >>> clamp(15, 0, 10)
        10
    """
    if lower > upper:  # type: ignore[operator]
        raise ValueError(
            f"lower bound ({lower}) must not be greater than upper bound ({upper})"
        )
    if value < lower:  # type: ignore[operator]
        return lower
    if value > upper:  # type: ignore[operator]
        return upper
    return value
