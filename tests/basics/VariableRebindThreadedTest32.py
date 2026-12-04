#     Copyright 2026, Kay Hayen, mailto:kay.hayen@gmail.com find license text at end of file


"""Module and closure variables assigned by threads while other threads use them."""

import sys
import threading

WRITER_ITERATIONS = 20000
START_VALUE = 10**30

writers_active = True
errors = []


class Payload(object):
    def __init__(self, n):
        self.n = n
        self.items = [n, n + 1]


def check(value):
    assert type(value) is Payload, type(value)
    assert value.items[0] == value.n, (value.items, value.n)


def check_count(value):
    assert type(value) is int, type(value)
    assert value >= START_VALUE, value


def make_handler(n):
    def handler():
        return Payload(n)

    return handler


global_handler = make_handler(0)
global_count = START_VALUE


def global_reader():
    while writers_active:
        check(global_handler())
        check_count(global_count)


def global_writer():
    global global_handler, global_count

    for i in range(WRITER_ITERATIONS):
        global_handler = make_handler(i)
        global_count += 1


def make_closure_users():
    state = Payload(0)
    count = START_VALUE
    text = "start"

    def reader():
        while writers_active:
            check(state)
            check_count(count)
            assert text.startswith("start"), text[:40]

    def writer():
        nonlocal state, count, text

        for i in range(WRITER_ITERATIONS):
            state = Payload(i)
            count += 1

            # CPython before 3.10 unbinds a variable for the in-place string
            # concatenation and can switch threads before it binds the result,
            # which makes its readers raise NameError.
            if sys.version_info >= (3, 10):
                text += "x"

            if i % 200 == 0:
                text = "start" + str(i)

    return reader, writer


def guarded(function, start_event):
    def run():
        start_event.wait()

        try:
            function()
        except BaseException as e:  # pylint: disable=broad-except
            errors.append("%s: %r" % (function.__name__, e))

    return run


def main():
    global writers_active

    closure_reader, closure_writer = make_closure_users()
    start_event = threading.Event()

    readers = [
        threading.Thread(target=guarded(function, start_event))
        for function in (global_reader, closure_reader) * 2
    ]
    writers = [
        threading.Thread(target=guarded(function, start_event))
        for function in (global_writer, closure_writer) * 2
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
