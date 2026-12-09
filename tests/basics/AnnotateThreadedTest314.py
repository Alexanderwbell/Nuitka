#     Copyright 2026, Kay Hayen, mailto:kay.hayen@gmail.com find license text at end of file


"""Annotated nested functions that several threads define for the first time at once."""

import threading

THREADS = 8
ITERATIONS = 20

errors = []


def make(token):
    def annotated(value: int) -> str:
        return str(value) + token

    return annotated


def make_closure(annotation):
    def annotated(value: annotation) -> annotation:
        return value

    return annotated


def make_class():
    class Container(object):
        def method(self, value: bytes) -> float:
            return value

    return Container


def definer(index, barrier):
    annotation = (int, str, float)[index % 3]

    def run():
        barrier.wait()

        try:
            for _i in range(ITERATIONS):
                assert make(str(index)).__annotations__ == {
                    "value": int,
                    "return": str,
                }
                assert make_closure(annotation).__annotations__ == {
                    "value": annotation,
                    "return": annotation,
                }
                assert make_class().method.__annotations__ == {
                    "value": bytes,
                    "return": float,
                }
        except BaseException as e:  # pylint: disable=broad-except
            errors.append("%d: %r" % (index, e))

    return run


def main():
    barrier = threading.Barrier(THREADS)

    threads = [
        threading.Thread(target=definer(index, barrier)) for index in range(THREADS)
    ]

    for thread in threads:
        thread.start()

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
