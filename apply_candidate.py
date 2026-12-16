from pathlib import Path
import sys

root = Path(sys.argv[1])
mode = sys.argv[2]
def replace(path, old, new):
    file = root / path
    with file.open(encoding="utf-8", newline="") as f:
        data = f.read()
    if data.count(old) != 1:
        raise RuntimeError(f"Unexpected source at {path}")
    with file.open("w", encoding="utf-8", newline="") as f:
        f.write(data.replace(old, new, 1))

if mode == "test":
    replace(
        "rosetta-source/src/test/java/cdm/base/math/functions/RoundToNearestImplTest.java",
        "\t@Test\n\tvoid shouldRoundDownToNearest() {",
        """\t@Test
\tvoid shouldRoundNonTerminatingQuotients() {
\t\tassertEquals(new BigDecimal("1002000"), roundToNearest.evaluate(new BigDecimal("1000001.23"), new BigDecimal("3000"), RoundingModeEnum.UP));
\t\tassertEquals(new BigDecimal("999000"), roundToNearest.evaluate(new BigDecimal("1000001.23"), new BigDecimal("3000"), RoundingModeEnum.DOWN));
\t\tassertEquals(new BigDecimal("-1002000"), roundToNearest.evaluate(new BigDecimal("-1000001.23"), new BigDecimal("3000"), RoundingModeEnum.UP));
\t\tassertEquals(new BigDecimal("-999000"), roundToNearest.evaluate(new BigDecimal("-1000001.23"), new BigDecimal("3000"), RoundingModeEnum.DOWN));
\t\tassertEquals(new BigDecimal("0.09"), roundToNearest.evaluate(new BigDecimal("0.08"), new BigDecimal("0.03"), RoundingModeEnum.UP));
\t\tassertEquals(new BigDecimal("0.06"), roundToNearest.evaluate(new BigDecimal("0.08"), new BigDecimal("0.03"), RoundingModeEnum.DOWN));
\t}

\t@Test
\tvoid shouldRoundDownToNearest() {""",
    )
elif mode == "fix":
    replace(
        "rosetta-source/src/main/java/cdm/base/math/functions/RoundToNearestImpl.java",
        "value.divide(nearest)\n\t\t\t\t.setScale(0, toRoundingMode(roundingMode))",
        "value.divide(nearest, 0, toRoundingMode(roundingMode))",
    )
else:
    raise ValueError(mode)
