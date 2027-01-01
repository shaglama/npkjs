"""Resource boundaries exercised by the existing CLI suite."""


def check_limits(check):
    check(["--work-limit", "4", "-e", "'🌍'"])
    check(["--work-limit", "3", "-e", "'🌍'"], code=6,
          error=b"<eval>:1:5: LimitError: work limit exceeded\n")
    check(["--heap-bytes", "0", "-e", "1"], code=6,
          error=b"<eval>:1:1: LimitError: heap limit below initial footprint\n")
    check(["--heap-bytes", "0", "--work-limit", "0", "--check", "-"], data=b"1+2")
    check(["--heap-bytes", "0", "--work-limit", "0", "-e", "1+"], code=1,
          error=b"<eval>:1:3: SyntaxError: expected expression\n")
    maximum = "9223372036854775807"
    check(["--heap-bytes", maximum, "--work-limit", maximum, "-p", "1+2"], b"3\n")
    check(["--work-limit", "000007", "-p", "1+2", "--work-limit", "0", "--stats"], b"3\n")
    check(["-p", "'--heap-bytes 0'"], b"--heap-bytes 0\n")
    check(["--work-limit", "272", "-"], b"3\n", data=b"console.log(1+2)")
    for flag in ("--work-limit", "--heap-bytes"):
        message = f"npkjs: {flag} expects an integer from 0 to {maximum}\n".encode()
        check([flag], code=2, error=message)
        for value in ("", "-1", "+1", " 1", "1 ", "١", "1.0", "0x10", "1_0", "9223372036854775808",
                      "9" * 500, "--help", "-p"):
            check([flag, value, "-e", "console.log(1)"], code=2, error=message)
    for flag in ("--work-limit", "--heap-bytes", "--stats", "--gc-stress"):
        option = [flag, "1000"] if flag in ("--heap-bytes", "--work-limit") else [flag]
        check(option + option + ["-e", "1"], code=2, error=f"npkjs: duplicate {flag}\n".encode())

    empty = check(["--stats", "--check", "-"], data=b"'abc'", stats={})
    if any(empty.values()):
        raise AssertionError(("syntax checking consumed guest resources", empty))
    start = check(["--stats", "-e", ""], stats={"work": 2, "instructions": 2, "requests": 0})
    floor = start["peakBytes"]
    check(["--stats", "--heap-bytes", str(floor - 1), "-e", ""], code=6, stats=empty,
          error=b"<eval>:1:1: LimitError: heap limit below initial footprint\n")
    for size in (floor, floor + 1):
        check(["--stats", "--heap-bytes", str(size), "-e", ""], stats=start)

    # Work includes lowering, bounded primitive kernels, variable-size
    # conversions and each instruction, including the final End.
    for source, units, instructions in [
        ("true", 2, 2), ("1+2", 6, 4), ("'🌍'", 4, 2), ("'a'+'b'", 8, 4),
        ("'ab' < 'abc'", 11, 4), ("+'123'", 9, 3), ("'0x10'==16n", 19, 4),
        ("2**3", 70, 4), ("2n**64n", 18, 4), ("3n**45n", 30, 4), ("1n<1.2", 46, 4),
        ("2n * 3n", 16, 4), ("10n / 3n", 16, 4), ("'a' + 42", 12, 4), ("1n<<100n", 20, 4),
    ]:
        end = 1 + len(source.encode("utf-16-le")) // 2
        check(["--stats", "--work-limit", str(units - 1), "-e", source], code=6,
              error=f"<eval>:1:{end}: LimitError: work limit exceeded\n".encode(),
              stats={"work": units - 1, "instructions": instructions - 1})
        for size in (units, units + 1):
            check(["--stats", "--work-limit", str(size), "-e", source],
                  stats={"work": units, "instructions": instructions})

    # Verify the location and atomicity of refusals inside an instruction.
    # A rejected charge consumes no work. Failed output writes no partial line.
    for mode, source, budget, used, col, output in [
        ("-e", "true", 0, 0, 1, b""),
        ("-e", "12345", 4, 0, 1, b""),
        ("-e", "'🌍'", 1, 0, 1, b""),
        ("-e", "'a'+'b'", 6, 5, 4, b""),
        ("-e", "+'123'", 7, 5, 1, b""),
        ("-e", "'ab' < 'abc'", 9, 8, 6, b""),
        ("-e", "2**3", 68, 5, 2, b""),
        ("-e", "1n<1.2", 44, 10, 3, b""),
        ("-e", "3n**45n", 20, 12, 3, b""),
        # Resolving the Reflect identifier can run out of work while
        # reading its descriptor after successful namespace creation.
        ("-p", "Reflect", 316, 316, 1, b""),
        ("-p", "1+2", 6, 6, 4, b""),
        ("-p", "2n ** 64n", 78, 58, 10, b""),
        ("-e", 'console.log("a","second",3n)', 292, 291, 12, b""),
        ("-e", "console.log(1);console.log(2)", 280, 280, 27, b"1\n"),
        ("-e", "console.log(1);'abcdef'", 6, 4, 16, b""),
    ]:
        check(["--stats", "--work-limit", str(budget), mode, source], output, 6,
              f"<eval>:1:{col}: LimitError: work limit exceeded\n".encode(), stats={"work": used})
    check(["--stats", "-p", "1n+1"], code=1, stats={"instructions": 3},
          error=b"<eval>:1:3: TypeError: cannot mix BigInt and Number\n")

    # Long generated text must be charged before a new atom, a join's
    # root stack or any output buffer can grow.
    size = 8192
    text = "x" * size
    source = f"'{text}'+'{text}'"
    check(["--stats", "--work-limit", str(4 * size + 2), "-p", source], code=6,
          error=f"<eval>:1:{size + 3}: LimitError: work limit exceeded\n".encode(),
          stats={"work": 2 * size + 3, "requests": 1, "instructions": 3})
    check(["--stats", "--work-limit", str(6 * size + 3), "-p", source], code=6,
          error=f"<eval>:1:{2 * size + 6}: LimitError: work limit exceeded\n".encode(),
          stats={"work": 4 * size + 4, "requests": 3, "instructions": 4})
    check(["--stats", "--work-limit", str(6 * size + 4), "-p", source], (2 * text + "\n").encode(),
          stats={"work": 6 * size + 4, "requests": 3, "instructions": 4})

    # Literal and computed strings have independent payload reservations.
    # The lower bound uses the ABI's observed empty heap, not a slot size.
    join = check(["--stats", "-e", "'a'+'b'"], stats={})
    for source, exact, col in [("'🌍'", floor + 4, 1), (f"'{text}'", floor + 2 * size, 1),
                               ("'a'+'b'", join["peakBytes"], 4)]:
        check(["--stats", "--heap-bytes", str(exact - 1), "-e", source], code=6, stats={"retries": 1},
              error=f"<eval>:1:{col}: LimitError: heap byte limit exceeded\n".encode())
        for size in (exact, exact + 1):
            check(["--stats", "--heap-bytes", str(size), "-e", source], stats={"peakBytes": exact})
    check(["--stats", "--heap-bytes", str(floor), "-p", "42"], b"42\n", stats={"work": 6})


def check_demo(check, path, output):
    counters = {"work": 797, "instructions": 62, "requests": 67, "retries": 0}
    check(["--stats", path], output, stats={**counters, "collections": 0})
    stress = ["--gc-stress", "--stats"]
    exact = check([*stress, path], output, stats={**counters, "collections": 67})
    peak = exact["peakBytes"]
    for extra in (0, 1):
        check([*stress, "--heap-bytes", str(peak + extra), "--work-limit", str(797 + extra), path],
              output, stats=exact)
    check([*stress, "--heap-bytes", str(peak - 1), path], b"9007199254740992\n9007199254740993n\ntrue\n", 6,
          f"{path}:7:32: LimitError: heap byte limit exceeded\n".encode(), stats={"instructions": 34})
    for flags in (["--stats"], stress):
        check([*flags, "--work-limit", "796", path], output, 6,
              f"{path}:11:1: LimitError: work limit exceeded\n".encode(), stats={"work": 796, "instructions": 61})
    check(["-p", "6*7"], b"42\n")
