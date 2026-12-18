from collections.abc import Callable, Iterator, Sequence
from typing import Generic, TypeVar


T = TypeVar('T')
U = TypeVar('U')


class Seq(Generic[T]):
    def __init__(self, items: Sequence[T]) -> None:
        self._iterate: Callable[[], Iterator[T]] = lambda: iter(items)

    def map(self, function: Callable[[T], U]) -> 'Seq[U]':
        result: Seq[U] = Seq(())
        result._iterate = lambda: map(function, self._iterate())
        return result

    def filter(self, predicate: Callable[[T], bool]) -> 'Seq[T]':
        result: Seq[T] = Seq(())
        result._iterate = lambda: filter(predicate, self._iterate())
        return result

    def take(self, count: int) -> list[T]:
        # zip сначала проверяет range, поэтому лишний элемент не читается.
        return [item for _, item in zip(range(count), self._iterate())]


if __name__ == '__main__':
    numbers = Seq([1, 2, 3, 4, 5])
    result = numbers.filter(lambda number: number % 2 == 0).map(str)
    print(result.take(2))
