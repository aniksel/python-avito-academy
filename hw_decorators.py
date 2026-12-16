import sys
from contextlib import contextmanager, redirect_stdout
from datetime import datetime
from functools import wraps


@contextmanager
def timestamped_stdout():
    stdout = sys.stdout
    original_write = stdout.write
    at_line_start = True

    def my_write(text):
        nonlocal at_line_start
        written = 0

        for line in text.splitlines(keepends=True):
            if at_line_start and line not in ('\n', '\r\n'):
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                original_write(f'[{timestamp}]: ')

            written += original_write(line)
            at_line_start = line.endswith('\n')

        return written

    stdout.write = my_write
    try:
        yield
    finally:
        stdout.write = original_write


def timed_output(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        with timestamped_stdout():
            return function(*args, **kwargs)

    return wrapper


def redirect_output(filepath):
    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            with open(filepath, 'w', encoding='utf-8') as output_file:
                with redirect_stdout(output_file):
                    return function(*args, **kwargs)

        return wrapper

    return decorator


@timed_output
def print_greeting(name):
    print(f'Hello, {name}!')


@redirect_output('function_output.txt')
def calculate():
    for power in range(1, 5):
        for number in range(1, 20):
            print(number ** power, end=' ')
        print()


def main():
    with timestamped_stdout():
        print('1, 2, 3')

    print_greeting('Nikita')
    calculate()


if __name__ == '__main__':
    main()
