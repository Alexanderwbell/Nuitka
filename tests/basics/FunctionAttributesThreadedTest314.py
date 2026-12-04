#     Copyright 2026, Kay Hayen, mailto:kay.hayen@gmail.com find license text at end of file


"""Function attributes created and assigned by threads while other threads read them.

Free-threaded CPython 3.13 itself fails for this, so it is only for 3.14 or
higher.
"""

import threading

WRITER_ITERATIONS = 20000

writers_active = True
errors = []


class Payload(object):
    def __init__(self, n):
        self.n = n
        self.items = [n, n + 1]


def check(value):
    assert type(value) is Payload, type(value)
    assert value.items[0] == value.n, (value.items, value.n)


def make_function(n):
    def function(a: Payload, b: Payload = None) -> Payload:
        return Payload(n)

    return function


shared_functions = [make_function(0)]


def created_reader():
    functions = shared_functions

    while writers_active:
        function = functions[0]

        assert type(function.__dict__) is dict
        assert function.__annotations__["a"] is Payload


def function_writer():
    functions = shared_functions

    for i in range(WRITER_ITERATIONS):
        functions[0] = make_function(i)


assigned_function = make_function(0)
assigned_function.__dict__ = {"value": Payload(0)}
assigned_function.__annotations__ = {"value": Payload(0)}


def assigned_reader():
    function = assigned_function

    while writers_active:
        check(function.__dict__["value"])
        check(function.__annotations__["value"])


def assigned_writer():
    function = assigned_function

    for i in range(WRITER_ITERATIONS):
        function.__dict__ = {"value": Payload(i)}
        function.__annotations__ = {"value": Payload(i)}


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

    start_event = threading.Event()

    readers = [
        threading.Thread(target=guarded(function, start_event))
        for function in (created_reader, assigned_reader) * 2
    ]
    writers = [
        threading.Thread(target=guarded(function, start_event))
        for function in (function_writer, assigned_writer, assigned_writer)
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
