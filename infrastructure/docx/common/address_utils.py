def is_minsk_address(address: str) -> bool:
    """Проверяет, содержит ли адрес название города Минск."""
    return "минск" in address.casefold()
