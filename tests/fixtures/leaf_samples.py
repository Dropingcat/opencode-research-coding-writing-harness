"""Заведомые дефекты для калибровки сканера. НЕ импортировать в продукт."""
import os
from typing import Any


def clean_typed(x: int) -> int:
    """Эталон: типы, docstring, нет дефектов."""
    return x + 1


def bad_untyped(x, y):
    global STATE
    try:
        work(x, y)
    except:
        pass
    return None


def broad_silent(path):
    """Широкий except без сигнала."""
    try:
        return open(path).read()
    except Exception:
        pass


def broad_logged(path):
    """Широкий except с логированием."""
    try:
        return open(path).read()
    except Exception as exc:
        print("failed: %s" % exc)
        return None


def narrow_return_none(path):
    """Узкий except без pass."""
    try:
        return open(path).read()
    except OSError:
        return None


# leaf-eval: allow-C4 reason="fail-open по контракту: лог не ломает вызывающего (05#fail-open)"
def waived_silent(path):
    """Подавление с reason."""
    try:
        return open(path).read()
    except Exception:
        pass


# leaf-eval: allow-C4
def waiver_without_reason(path):
    """Директива без reason обязана быть отклонена."""
    try:
        return open(path).read()
    except Exception:
        pass


# leaf-eval: allow-B3 reason="точка инжекции идентичности сессии (T-02)"
def env_injection() -> str:
    return os.environ.get("DOM_PRINCIPAL") or "owner"


def any_typed(x: Any) -> Any:
    """typing.Any в аннотациях."""
    return x


def outer(a: int) -> int:
    """Вложенная функция не должна увеличивать метрики родителя."""
    def inner(b: int) -> int:
        try:
            return b
        except:
            pass
    return inner(a)