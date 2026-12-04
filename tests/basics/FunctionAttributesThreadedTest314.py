#     Copyright 2026, Kay Hayen, mailto:kay.hayen@gmail.com find license text at end of file


"""Function attributes created and assigned by threads while other threads read them.

Free-threaded CPython 3.13 itself fails for this, so it is only for 3.14 or
higher.
"""

import threading

WRITER_ITERATIONS = 5000
READER_ITERATIONS = 100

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


def make_function(n):
    def function(a: Payload, b: Payload = None) -> Payload:
        return Payload(n)

    return function


shared_functions = [make_function(0)]


def created_reader():
    function = shared_functions[0]

    assert type(function.__dict__) is dict
    assert function.__annotations__["a"] is Payload


def function_writer(i):
    shared_functions[0] = make_function(i)


assigned_function = make_function(0)
assigned_function.__dict__ = {"value": Payload(0)}
assigned_function.__annotations__ = {"value": Payload(0)}
assigned_function.__type_params__ = (Payload(0),)


def assigned_reader():
    function = assigned_function

    check(function.__dict__["value"])
    check(function.value)
    check(function.__annotations__["value"])
    check(function.__type_params__[0])
    assert type(function.__module__) is str


def assigned_writer(i):
    function = assigned_function

    function.__dict__ = {"value": Payload(i)}
    function.__annotations__ = {"value": Payload(i)}
    function.__type_params__ = (Payload(i),)


def module_writer(i):
    # CPython stops all threads for this assignment, which makes it slow.
    if i % 20 == 0:
        assigned_function.__module__ = "module_%d" % i


def readers_behind():
    return min(reader_iterations) < READER_ITERATIONS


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
            i = 0

            while i < WRITER_ITERATIONS or readers_behind():
                function(i)
                i += 1
        except BaseException as e:  # pylint: disable=broad-except
            errors.append("%s: %r" % (function.__name__, e))

    return run


def main():
    global writers_active

    start_event = threading.Event()

    reader_functions = (created_reader, assigned_reader) * 2
    reader_iterations.extend([0] * len(reader_functions))

    readers = [
        threading.Thread(target=reading(function, index, start_event))
        for index, function in enumerate(reader_functions)
    ]
    writers = [
        threading.Thread(target=writing(function, start_event))
        for function in (
            function_writer,
            assigned_writer,
            assigned_writer,
            module_writer,
        )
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
