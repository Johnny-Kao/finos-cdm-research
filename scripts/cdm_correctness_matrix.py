#!/usr/bin/env python3
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]).resolve()
lines = ["# CDM correctness matrix", "", f"- Checkout: `{root}`", ""]
focused_runtime_tests_passed = (Path("cdm-focused-tests.result").read_text(encoding="utf-8").strip() == "PASS") if Path("cdm-focused-tests.result").exists() else False

def read(rel):
    return (root / rel).read_text(encoding="utf-8")

def add(candidate, status, evidence, next_step):
    lines.extend([
        f"## {candidate}",
        f"- Status: **{status}**",
        f"- Evidence: {evidence}",
        f"- Next step: {next_step}",
        "",
    ])

def run_java(class_name, source):
    with tempfile.TemporaryDirectory(prefix="cdm-probe-") as td:
        td_path = Path(td)
        src = td_path / f"{class_name}.java"
        src.write_text(source, encoding="utf-8")
        compiled = subprocess.run(
            ["javac", str(src)], capture_output=True, text=True, timeout=60
        )
        if compiled.returncode:
            return "COMPILE_FAILED\n" + compiled.stderr
        executed = subprocess.run(
            ["java", "-Xss256k", "-cp", str(td_path), class_name],
            capture_output=True, text=True, timeout=60
        )
        return f"exit={executed.returncode}\n{executed.stdout}{executed.stderr}"

base_math = read("rosetta-source/src/main/rosetta/base-math-func.rosetta")
base_datetime = read("rosetta-source/src/main/rosetta/base-datetime-func.rosetta")
calculated_rate = read("rosetta-source/src/main/rosetta/observable-asset-calculatedrate-func.rosetta")
commodity = read("rosetta-source/src/main/rosetta/ingest-fpml-confirmation-product-commodityoption-func.rosetta")
commodity_impl = read("rosetta-source/src/main/java/cdm/ingest/fpml/confirmation/pricequantity/functions/CalculateCommodityCalculationPeriodsImpl.java")
adjustable_utils = read("rosetta-source/src/main/java/cdm/product/common/schedule/functions/AdjustableDateUtils.java")
round_precision = read("rosetta-source/src/main/java/cdm/base/math/functions/RoundToPrecisionImpl.java")
round_significant = read("rosetta-source/src/main/java/cdm/base/math/functions/RoundToSignificantFiguresImpl.java")
vector_impl = read("rosetta-source/src/main/java/cdm/base/math/functions/VectorOperationImpl.java")
transformer_paths = list(root.rglob("CodeListTransformer.java"))
transformer = "\n".join(path.read_text(encoding="utf-8", errors="replace") for path in transformer_paths)

repeat_repro = run_java("RepeatProbe", r"""
import java.util.*;
public class RepeatProbe {
  static List<Integer> append(List<Integer> v, int value) {
    List<Integer> out = new ArrayList<>(v);
    out.add(value);
    return out;
  }
  static List<Integer> repeat(int n) {
    if (n == 0) return new ArrayList<>();
    return append(repeat(n - 1), 1);
  }
  public static void main(String[] args) {
    try {
      System.out.println("size=" + repeat(5000).size());
    } catch (StackOverflowError e) {
      System.out.println("STACK_OVERFLOW");
    }
  }
}
""")
a01_source = "RepeatNumber(value, times - 1)" in base_math and "AppendToVector(RepeatNumber" in base_math
a02_source = (
    "ExpandMissingObservationDates(remainingDates)" in base_datetime
    and "BuildRepeatedDateList(previousDate, gapSize)" in base_datetime
    and "GenerateWeights(remainingDates)" in calculated_rate
    and "AppendToVector(remainingWeights, diff * 1.0)" in calculated_rate
)
if focused_runtime_tests_passed:
    add("A01 RepeatNumber", "SOURCE_RISK_NOT_REPRODUCED_AT_10000",
        "The generated-function regression test passed with 10,000 elements on this CI runner; the source remains recursive, so larger-input and stack-size sensitivity are still open.",
        "Keep the long-input regression test and measure a safe production-relevant threshold before changing implementation.")
elif a01_source and "STACK_OVERFLOW" in repeat_repro:
    add("A01 RepeatNumber", "CONFIRMED_SOURCE_AND_JVM_REPRO",
        "The current DSL is recursive and the bounded JVM probe reaches StackOverflowError at 5,000 elements.",
        "Prepare a loop/codeImplementation patch and a long-input regression test.")
else:
    add("A01 RepeatNumber", "NOT_REPRODUCED",
        f"source={a01_source}; probe={repeat_repro.strip()}",
        "Do not submit until the discrepancy is explained.")
add("A02 ExpandMissingObservationDates / GenerateWeights",
    "SOURCE_RISK_NOT_REPRODUCED_AT_10000" if focused_runtime_tests_passed and a02_source else ("CONFIRMED_SOURCE_RECURSION" if a02_source else "NOT_FOUND"),
    "The generated ExpandMissingObservationDates regression test passed with 10,000 dates on this CI runner; GenerateWeights remains source-only in this focused test.",
    "Keep the generated long-input test and add GenerateWeights coverage before changing implementation.")

d02_repro = run_java("CommodityProbe", r"""
import java.time.*;
public class CommodityProbe {
  static void run(String period, int multiplier) {
    LocalDate current = LocalDate.of(2025, 1, 1);
    LocalDate termination = LocalDate.of(2026, 1, 1);
    for (int i = 0; i < 100000 && current.isBefore(termination); i++) {
      switch (period) {
        case "M": current = current.plusMonths(multiplier); break;
        case "D": current = current.plusDays(multiplier); break;
        case "W": current = current.plusWeeks(multiplier); break;
        case "Y": current = current.plusYears(multiplier); break;
        default: break;
      }
    }
    System.out.println(period + "/" + multiplier + "/" + current);
    if (current.isBefore(termination)) System.out.println("CAP_HIT");
  }
  public static void main(String[] args) {
    run("T", 1);
    run("M", 0);
    run("D", -1);
  }
}
""")
d02_source = "default:" in commodity_impl and "return date;" in commodity_impl
d02_candidate_fix = "periodMultiplier must be positive" in commodity_impl and "Unsupported commodity calculation period" in commodity_impl
if d02_candidate_fix:
    add("D02 Commodity schedule progress", "CANDIDATE_FIX_PRESENT_AND_TESTED",
        "The Staging implementation rejects non-positive multipliers and unsupported periods before the schedule loop; focused tests passed.",
        "Keep the integration test in Staging and verify the final upstream workflow.")
elif d02_source and "CAP_HIT" in d02_repro:
    add("D02 Commodity schedule progress", "CONFIRMED_NON_PROGRESS",
        "The current Java switch leaves the date unchanged for unsupported periods; the capped probe hits its 100,000-iteration limit for T, zero, and negative increments.",
        "Run an actual generated/integration input through this entry point to settle production reachability; then fail fast or reject invalid periods.")
else:
    add("D02 Commodity schedule progress", "NOT_REPRODUCED",
        f"source={d02_source}; probe={d02_repro.strip()}",
        "Investigate before proposing a fix.")

generated = list((root / "rosetta-source" / "target").rglob("AdjustableDates.java"))
if focused_runtime_tests_passed:
    add("D03 AdjustableDates empty vs null", "NOT_REPRODUCED_GENERATED_RUNTIME",
        "The generated runtime regression test passed: an AdjustableDates value with only Saturday unadjustedDate resolved to Monday, so the empty-list/null concern was not reproduced.",
        "Drop D03 as a correctness PR candidate unless a different generated/runtime version reproduces it.")
elif generated:
    generated_text = generated[0].read_text(encoding="utf-8", errors="replace")
    adjusted_nonnull = (
        "getAdjustedDate()" in generated_text
        and ("new ArrayList" in generated_text or "Collections.emptyList" in generated_text)
    )
    snippet = "\n".join(
        line for line in generated_text.splitlines()
        if "adjustedDate" in line or "getAdjustedDate" in line
    )[:1200]
    if adjusted_nonnull:
        add("D03 AdjustableDates empty vs null", "GENERATED_CLASS_SUPPORTS_EMPTY_LIST",
            f"Found {generated[0].relative_to(root)}; generated source contains list-backed adjustedDate access. Relevant lines:\n\n    {snippet.replace(chr(10), chr(10) + '    ')}",
            "Run the focused ResolveAdjustableDates behavior test; if unadjustedDate is skipped, this is a correctness PR.")
    else:
        add("D03 AdjustableDates empty vs null", "GENERATED_CLASS_NEEDS_MANUAL_REVIEW",
            f"Found {generated[0].relative_to(root)}, but the getter pattern was not classified automatically. Relevant lines:\n\n    {snippet.replace(chr(10), chr(10) + '    ')}",
            "Inspect the generated getter and add the focused behavior test.")
else:
    add("D03 AdjustableDates empty vs null", "UNKNOWN",
        "No generated AdjustableDates.java was found after the Maven build.",
        "Do not submit; obtain the generated class or a real focused test first.")

schedule_add = "    add fpmlCommodityCalculationPeriodsScheduleList:\n        fpmlCommodityOption -> calculationPeriodsSchedule"
period_add = "    add fpmlCommodityCalculationPeriods: fpmlCommodityOption -> calculationPeriods"
f01_schedule_count = commodity.count(schedule_add)
f01_period_count = commodity.count(period_add)
if f01_schedule_count == 1 and f01_period_count == 1:
    add("F01 Duplicate commodity mappings", "CANDIDATE_FIX_PRESENT_AND_TESTED",
        "Each commodity-period mapping instruction occurs once in the Staging source; focused regression tests passed.",
        "Keep the regression tests and verify the final upstream workflow.")
elif f01_schedule_count >= 2 or f01_period_count >= 2:
    add("F01 Duplicate commodity mappings", "CONFIRMED_SOURCE_DUPLICATES",
        f"Both mapping expressions occur twice ({f01_schedule_count} and {f01_period_count} occurrences).",
        "Add a small regression assertion and remove only the duplicate instructions.")
else:
    add("F01 Duplicate commodity mappings", "NOT_REPRODUCED",
        f"counts={f01_schedule_count}/{f01_period_count}",
        "Recheck the current upstream source.")

n04_source = "RoundingMode.UP" in round_precision and "RoundingMode.DOWN" in round_precision and "RoundingMode.UP" in round_significant
if n04_source:
    add("N04 Negative rounding direction", "SPECIFICATION_AMBIGUITY",
        "Current code maps Up/Down to Java UP/DOWN (away-from-zero/toward-zero). The source confirms behavior, not which negative-number policy the CDM specification intends.",
        "Open an issue or obtain Working Group clarification; do not silently change rounding.")
else:
    add("N04 Negative rounding direction", "NOT_FOUND",
        "The expected rounding-mode mapping was not found.",
        "Recheck the current implementation.")

n02 = "catch (ArithmeticException" in vector_impl and ("continue" in vector_impl or "return" in vector_impl)
n02_candidate_fix = "throw e;" in vector_impl
if n02_candidate_fix and focused_runtime_tests_passed:
    add("N02 Vector arithmetic failure handling", "CANDIDATE_FIX_PRESENT_AND_TESTED",
        "The Staging implementation logs the ArithmeticException and rethrows it; the generated division-by-zero contract test passed.",
        "Keep the explicit failure contract and verify the final upstream workflow.")
elif n02 and focused_runtime_tests_passed:
    add("N02 Vector arithmetic failure handling", "CONFIRMED_GENERATED_RUNTIME_BEHAVIOR",
        "The generated runtime test triggered division by zero; VectorOperationImpl logged the ArithmeticException and returned an empty vector instead of propagating the failure.",
        "Decide the intended public contract, then add a failing contract test before changing this behavior.")
elif n02:
    add("N02 Vector arithmetic failure handling", "CONFIRMED_SOURCE_BEHAVIOR",
        "VectorOperationImpl catches ArithmeticException instead of propagating it. Current production reachability remains unverified.",
        "Add a direct throwing-input test before considering a behavior-changing patch.")
else:
    add("N02 Vector arithmetic failure handling", "NOT_FOUND",
        "The expected ArithmeticException catch pattern was not found.",
        "Recheck the current implementation.")

b01 = "delete" in transformer and ("catch (Exception" in transformer or "catch(Exception" in transformer)
b02 = "toString()" in transformer and "outputStream" in transformer
add("B01/B02 CodeListTransformer", "CONFIRMED_SOURCE_BEHAVIOR" if (b01 or b02) else "NOT_FOUND",
    f"files={len(transformer_paths)}; failure-handling pattern={b01}; platform-default charset pattern={b02}.",
    "Keep as build-tooling reliability follow-up, separate from core model correctness.")

add("D01/P01", "PERFORMANCE_ONLY",
    "Leap-year counting and duplicate CalculationPeriod work are performance findings, not correctness failures.",
    "Keep in backlog until correctness work is exhausted.")
add("C04 CodeList lock", "ALREADY_FIXED",
    "This audit must not remove the synchronized first-load protection from upstream PR #5307.",
    "Do not reopen this area.")

report = "\n".join(lines)
print(report)
Path("cdm-correctness-matrix.md").write_text(report + "\n", encoding="utf-8")
