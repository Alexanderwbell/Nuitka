#     Copyright 2026, Kay Hayen, mailto:kay.hayen@gmail.com find license text at end of file


"""Special methods of a class replaced by a thread while other threads call them."""

from __future__ import print_function

import threading

WRITER_ITERATIONS = 100000
READER_ITERATIONS = 100000

writers_active = True
errors = []
reader_iterations = []


class Payload(object):
    def __init__(self, n):
        self.n = n
        self.items = [n, n + 1]


def check(value):
    assert type(value) is Payload, type(value)
    assert value.items[0] == value.n, (value.items, value.n)


class Thing(object):
    def __init__(self):
        self.value = Payload(0)


def make_init(n):
    def __init__(self):
        self.value = Payload(n)

    return __init__


def readers_behind():
    return min(reader_iterations) < READER_ITERATIONS


def init_reader():
    check(Thing().value)


def init_writer():
    i = 0

    while i < WRITER_ITERATIONS or readers_behind():
        Thing.__init__ = make_init(i)
        i += 1


class Context(object):
    def __enter__(self):
        return Payload(0)

    def __exit__(self, exc_type, exc_value, exc_tb):
        return False


def make_enter(n):
    def __enter__(self):
        return Payload(n)

    return __enter__


shared_context = Context()


def with_reader():
    with shared_context as value:
        check(value)


def with_writer():
    i = 0

    while i < WRITER_ITERATIONS or readers_behind():
        Context.__enter__ = make_enter(i)
        i += 1


def reading(function, index, start_event):
    def run():
        start_event.wait()

        try:
            while writers_active:
                function()
                reader_iterations[index] += 1
        except BaseException as e:  # pylint: disable=broad-except
            errors.append("%s: %r" % (function.__name__, e))
        finally:
            # The writers wait for the readers, also for one that gave up.
            reader_iterations[index] = READER_ITERATIONS

    return run


def writing(function, start_event):
    def run():
        start_event.wait()

        try:
            function()
        except BaseException as e:  # pylint: disable=broad-except
            errors.append("%s: %r" % (function.__name__, e))

    return run


def main():
    global writers_active

    start_event = threading.Event()

    reader_functions = (init_reader, with_reader) * 2
    reader_iterations.extend([0] * len(reader_functions))

    readers = [
        threading.Thread(target=reading(function, index, start_event))
        for index, function in enumerate(reader_functions)
    ]
    writers = [
        threading.Thread(target=writing(function, start_event))
        for function in (init_writer, with_writer)
    ]

    for thread in readers + writers:
        thread.start()

    start_event.set()

    for thread in writers:
        thread.join()

    writers_active = False

    for thread in readers:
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
