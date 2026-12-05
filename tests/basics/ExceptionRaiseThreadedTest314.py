#     Copyright 2026, Kay Hayen, mailto:kay.hayen@gmail.com find license text at end of file


"""One exception instance raised and handled by several threads at once.

Free-threaded CPython 3.13 itself crashes for this, so it is only for 3.14 or
higher.
"""

import sys
import threading

ITERATIONS = 20000
OVERLAP_ITERATIONS = 5000

# CPython adds to the traceback of an exception instance every time it is
# raised, and releases a very long traceback chain with deep recursion.
TRACEBACK_RESET_INTERVAL = 16

errors = []
iterations = []

shared_exception = ValueError("shared")


def check(exception):
    assert exception is shared_exception, exception


def keep_raising(index):
    if iterations[index] >= ITERATIONS and min(iterations) >= OVERLAP_ITERATIONS:
        return False

    if iterations[index] % TRACEBACK_RESET_INTERVAL == 0:
        shared_exception.__traceback__ = None

    iterations[index] += 1

    return True


def plain_raiser(index):
    while keep_raising(index):
        try:
            raise shared_exception
        except ValueError as e:
            check(e)


def context_raiser(index):
    while keep_raising(index):
        try:
            raise KeyError("first")
        except KeyError:
            try:
                raise shared_exception
            except ValueError as e:
                check(e)


def cause_raiser(index):
    while keep_raising(index):
        try:
            raise shared_exception from KeyError("cause")
        except ValueError as e:
            check(e)


def re_raiser(index):
    while keep_raising(index):
        try:
            try:
                raise shared_exception
            except ValueError:
                raise
        except ValueError as e:
            check(e)


def traceback_reader(index):
    while keep_raising(index):
        try:
            raise shared_exception
        except ValueError as e:
            traceback = e.__traceback__
            count = 0

            while traceback is not None and count < 5:
                assert traceback.tb_frame is not None
                traceback = traceback.tb_next
                count += 1

            check(sys.exc_info()[1])


def raise_level3():
    raise shared_exception


def raise_level2():
    raise_level3()


def raise_level1():
    raise_level2()


def nested_raiser(index):
    while keep_raising(index):
        try:
            raise_level1()
        except ValueError as e:
            check(e)


def traceback_remover(index):
    while keep_raising(index):
        try:
            raise shared_exception.with_traceback(None)
        except ValueError as e:
            check(e)


class Swallow(object):
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, exc_tb):
        check(exc_value)
        assert exc_tb is None or exc_tb.tb_frame is not None

        return True


def with_raiser(index):
    while keep_raising(index):
        with Swallow():
            raise shared_exception


def raising_generator():
    yield 1
    raise shared_exception


def waiting_generator():
    try:
        yield 1
    except ValueError:
        yield 2


def generator_raiser(index):
    while keep_raising(index):
        try:
            for _value in raising_generator():
                pass
        except ValueError as e:
            check(e)

        generator = waiting_generator()
        next(generator)
        assert generator.throw(shared_exception) == 2

        try:
            waiting_generator().throw(shared_exception)
        except ValueError as e:
            check(e)


def raising(function, index, start_event):
    def run():
        start_event.wait()

        try:
            function(index)
        except BaseException as e:  # pylint: disable=broad-except
            errors.append("%s: %r" % (function.__name__, e))
        finally:
            # The threads wait for all of them, also for one that gave up.
            iterations[index] = ITERATIONS

    return run


def main():
    start_event = threading.Event()

    functions = (
        plain_raiser,
        context_raiser,
        cause_raiser,
        re_raiser,
        traceback_reader,
        nested_raiser,
        traceback_remover,
        with_raiser,
        generator_raiser,
    )
    iterations.extend([0] * len(functions))

    threads = [
        threading.Thread(target=raising(function, index, start_event))
        for index, function in enumerate(functions)
    ]

    for thread in threads:
        thread.start()

    start_event.set()

    for thread in threads:
        thread.join()

    print(errors[:3] or "OK")


main()

#     Python tests originally created or extracted from other peoples work. The
#     parts were too small to be protected.
#
#     Licensed under the Apache License, Version 2.0 (the "License");
#     you may not use this file except in compliance with the License.
#     You may obtain a copy of the License at
#
#        http://www.apache.org/licenses/LICENSE-2.0
#
#     Unless required by applicable law or agreed to in writing, software
#     distributed under the License is distributed on an "AS IS" BASIS,
#     WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#     See the License for the specific language governing permissions and
#     limitations under the License.
