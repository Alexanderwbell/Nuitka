#     Copyright 2026, Kay Hayen, mailto:kay.hayen@gmail.com find license text at end of file


"""Function defaults assigned by threads while other threads call the functions.

Free-threaded CPython 3.13 itself crashes for this, so it is only for 3.14 or
higher.
"""

import threading

WRITER_ITERATIONS = 500

writers_active = True
errors = []


class Payload(object):
    def __init__(self, n):
        self.n = n
        self.items = [n, n + 1]


def check(value):
    assert type(value) is Payload, type(value)
    assert value.items[0] == value.n, (value.items, value.n)


def with_defaults(a, b=Payload(0), c=Payload(0)):
    return a, b, c


def defaults_reader():
    while writers_active:
        # The defaults can be too few for a call at times.
        try:
            result = with_defaults(Payload(-1))
        except TypeError:
            result = ()

        for value in result:
            check(value)

        try:
            result = with_defaults(Payload(-1), Payload(-1))
        except TypeError:
            result = ()

        for value in result:
            check(value)


def defaults_writer():
    for i in range(WRITER_ITERATIONS):
        with_defaults.__defaults__ = (Payload(i), Payload(i))
        with_defaults.__defaults__ = (Payload(i),)
        with_defaults.__defaults__ = None


def with_kw_defaults(*, b=Payload(0), c=Payload(0)):
    return b, c


def kw_defaults_reader():
    while writers_active:
        try:
            result = with_kw_defaults()
        except TypeError:
            result = ()

        for value in result:
            check(value)


def kw_defaults_writer():
    for i in range(WRITER_ITERATIONS):
        with_kw_defaults.__kwdefaults__ = {"b": Payload(i), "c": Payload(i)}
        with_kw_defaults.__kwdefaults__ = None


class Holder(object):
    def method(self, a=Payload(0), b=Payload(0)):
        return a, b


def method_reader():
    bound = Holder().method

    while writers_active:
        try:
            result = bound()
        except TypeError:
            result = ()

        for value in result:
            check(value)


def method_writer():
    for i in range(WRITER_ITERATIONS):
        Holder.method.__defaults__ = (Payload(i), Payload(i))
        Holder.method.__defaults__ = (Payload(i),)


def attribute_reader():
    while writers_active:
        for value in with_defaults.__defaults__ or ():
            check(value)

        for value in (with_kw_defaults.__kwdefaults__ or {}).values():
            check(value)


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
        for function in (
            defaults_reader,
            kw_defaults_reader,
            method_reader,
            attribute_reader,
        )
        * 2
    ]
    writers = [
        threading.Thread(target=guarded(function, start_event))
        for function in (
            defaults_writer,
            defaults_writer,
            kw_defaults_writer,
            method_writer,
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
